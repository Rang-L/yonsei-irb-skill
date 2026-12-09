# 연세대 IRB 서류 스킬

연구계획서 한 부를 넣으면 연세대학교 IRB(신촌) 신규 심의 서류 묶음이 나오는 Claude 스킬 7개입니다.
정보 추출, 심의 유형 판단, 공식 서식 기입, 설명문·동의, 위험·개인정보, 일관성 검사·모의심사까지 6단계를 나눠 맡깁니다.

실제 석사논문 IRB 서류를 AI에 처음부터 끝까지 맡겨 본 과정을 정리했습니다.
모의심사 세 번에서 나온 지적 26건이 점검표로 들어 있습니다. [사례 보기](examples/사례_애착회피_도움추구.md)

**서명과 제출은 연구자가 합니다.** 이 스킬은 서류를 쓰고 점검만 합니다.
비밀번호 입력, 메일 발송, e-IRB 제출은 하지 않습니다.

## 설치

Claude Code에서:

```bash
git clone https://github.com/Rang-L/yonsei-irb-skill.git
cp -r yonsei-irb-skill/skills/irb* ~/.claude/skills/
```

플러그인으로:

```
/plugin marketplace add Rang-L/yonsei-irb-skill
/plugin install yonsei-irb
```

Claude Code가 없으면 `SKILL.md` 하나를 채팅 맨 앞에 붙여 넣어도 그 단계는 돌아갑니다.
다만 일관성 검사 스크립트는 쓸 수 없습니다.

그다음 [`templates/연구정보.md`](templates/연구정보.md)를 채우거나, 연구계획서를 주고
"연구정보 채워줘"라고 하세요. 모든 스킬이 이 파일을 기준으로 씁니다.

## 스킬 7개

| 명령 | 단계 | 하는 일 |
|---|---|---|
| `/irb` | 전체 | 6단계를 순서대로 돌리고, 단계마다 넘어가는 조건을 점검. 진행 현황과 직접 할 일 정리 |
| `/irb-extract` | 1 | 연구계획서에서 목적, 대상, 표집, 인원 산출 근거, 절차, 척도, 보상, 개인정보를 뽑아 연구정보 표로 |
| `/irb-type` | 2 | 심의면제·신속·정규 예상과 근거, 제출할 서식 목록. [판단 항목](skills/irb-type/criteria.json) |
| `/irb-forms` | 3 | e-IRB 공식 서식 칸 순서대로 문안 작성. [서식 목록](skills/irb-forms/references/서식목록.md), [규정 요약](skills/irb-forms/references/연세대_규정요약.md) |
| `/irb-consent` | 4 | 온라인 설명문(공지 61 양식), 동의 문구, 서면동의면제 사유서, 모집문건 |
| `/irb-privacy` | 5 | 자료 흐름표(수집 → 저장 → 이관 → 삭제)부터 만들고 위험·이익, 개인정보, 보상·중복 응답 문장 작성 |
| `/irb-check` | 6 | 설문지 첨부 확인, 서류 간 일관성 검사(스크립트), 최신본 확인, [26개 항목](skills/irb-check/rubric.json) 모의심사 |

## 실제로 돌아가는 스크립트

Python 3만 있으면 됩니다. 한글(hwp) 파일은 `pip install olefile`이 필요합니다.

**서류 간 일관성 검사**: 표본 수, 기간, 문항 수, 척도명, 보상이 서류마다 같은지 대조합니다.

```bash
python3 skills/irb-check/scripts/consistency.py facts.json 서식기입본.md 설명문.docx 제출서식/*.hwp
```
```
✗ 총 연구대상자 수: 기준 '390명'
    모집문건.docx: 400명
✗ 연구 종료일: 기준 '2027년 3월 31일'
    설명문.docx: 2027년 12월 31일
✓ 보상 금액: '1,500원'
불일치 2건
```

`facts.json`은 [`facts.example.json`](skills/irb-check/facts.example.json)을 복사해 자기 연구 값으로 바꿉니다.

**서류 글자 추출**: hwp, hwpx, docx에서 글자만 뽑습니다. 웹 한글에서 고친 서식을 제대로 내려받았는지 확인할 때 씁니다.

```bash
python3 skills/irb-check/scripts/doc_text.py "6. 온라인 설명문.hwp"
```

## 흐름

```
연구계획서 ─▶ 1 정보 추출 ─▶ 2 심의 유형 ─▶ 3 서식 기입 ─▶ 4 설명문·동의 ─▶ 5 위험·개인정보 ─▶ 6 점검
                  ▲                                                                       │
                  └────────────── 불일치·필수 보완이 나오면 해당 단계로 돌아감 ─────────────┘
```

## 한계

- 규정은 2023.12 가이드라인(Ver1.3)과 2026년 12월 e-IRB 공지 기준입니다. 제출 전에 최신 공지를 확인하세요.
- 서식 원본은 e-IRB 로그인이 필요해 저장소에 넣지 않았습니다.
- 모의심사는 실제 위원회 결과가 아닙니다.
- 설문 연구(온라인, 최소위험)에 맞춰져 있습니다. 임상·인체유래물 연구에는 맞지 않습니다.
- hwp 읽기는 HWP5 형식만 지원합니다. 배포용(암호화) 문서는 읽지 못합니다.

## 라이선스

MIT
