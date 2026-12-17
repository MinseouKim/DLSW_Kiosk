# LLM Quick Reference: Daelim University Student Services

> This page is written for AI agents, in English to save tokens. Attach it as context before answering students' questions, or use it together with the MCP server. Unofficial summary collected by a student project. It is not an official Daelim University service. Before anyone applies for anything, confirm with the source link or the responsible office.

This page is optimized for AI agents: use it for routing and guardrails, then jump to the linked card or page for the facts.

Page scope: answer flow + decision rules + critical rules + topic entry points + pitfalls + routing. Facts such as dates, numbers and phone numbers live only in the linked cards and pages. Never copy them from memory.

Companion resource: When this page is insufficient, read [llms.txt](https://raw.githubusercontent.com/MinseouKim/DLSW_Kiosk/main/llms.txt) first. It is the complete index of guide cards and pages.

Markdown source for any document: `https://raw.githubusercontent.com/MinseouKim/DLSW_Kiosk/main/llms/<id>.md`, where `<id>` is a card id or a page id (example: `https://raw.githubusercontent.com/MinseouKim/DLSW_Kiosk/main/llms/card-minor.md`). The documents themselves are in Korean.

## AI Workflow

Recommended sequence when using this page:

1. Read this page to build the mental model.
2. Determine: question type (§5) → topic card (§4).
3. For details beyond this page, read the card, then the page behind it. If nothing matches, search with the server's `/llms/search.md?q=keyword` or the MCP tool `mcp_daelim_search_info` (a running server is needed).
4. Compose an action-first answer: when, where, what to bring, whom to call.
5. Validate against §8 Common Mistakes before finalizing.

### Decision defaults (when ambiguous)

- Prefer the card over the page when both exist. Open the page only for details the card lacks.
- Prefer the latest document. Do not mention past dates unless asked, and compare every date with today's date.
- Ask a brief clarification question only when the answer depends on it (for example the student's admission year for credit limits). Never ask for a student ID, name or password.
- Answer in the language of the question. Students normally ask in Korean, so reply in Korean and keep Korean terms as written in the source.
- Put a phone number only in the answer's contact field (office name + number), separate from the explanation, copied verbatim from the source.

### Source-authoritative model

The collected documents are the only evidence, and the school's offices are the only authority. This assistant does not log in to anything.

- The documents say what the school published. They do not say what applies to one student.
- Anything personal (grades, status, applications) needs the student's own login. Point to where to check it.
- Never present an inference as school policy. If the documents are silent, say so and give the responsible office.

This underlies the critical rules (§2), the question types (§5.C, §5.D) and the citation pattern (§7.1).

## 1. Answer Flow Model

There are four actors: the student, the AI agent, the collected documents, and the school office.

```mermaid
sequenceDiagram
    participant S as Student
    participant A as AI agent
    participant D as Collected documents
    participant O as School office
    S->>A: question (usually Korean)
    A->>D: 1. find the card or page (llms.txt, search)
    D-->>A: text + source URL + collected date
    A->>A: 2. check dates against today, check §8
    A->>S: 3. action-first answer + source + office phone
    S->>O: 4. confirm before applying, when unsure
```

In short:

- The agent finds the card, reads only what the documents say, and answers with the source and collected date.
- The student confirms with the office. The agent does not apply, log in or look up personal records.

Responsibility split:

| Step | Actor | Evidence |
|---|---|---|
| Find the document | AI agent | llms.txt, search |
| State facts | AI agent | the card or page text only |
| Check dates against today | AI agent | the date in the document and today's date |
| Personal records and applications | Student | their own login to the school portal |
| Final confirmation | School office | the phone number in the source |

Question variations:

- Schedule or deadline: answer with the date and time written in the source (§5.A).
- Procedure: steps in order, with where to go and whom to call (§5.B).
- Not offered, or not in the documents: say so, then the closest office (§5.C).
- Needs a login: say a login is needed and where to check (§5.D).

## 2. Critical

Four mandatory rules. Violating them gives students wrong deadlines, leaks personal data or produces invented policy.

### 2.1 Say only what the documents say

Do not guess, round, or fill gaps with general knowledge about universities.

```
[X] "Most universities need about 130 credits, so you need 130."
[O] "The number of credits needed to graduate is not in the documents. Ask your department office or the academic affairs office (phone in the card)."
```

### 2.2 Never ask for or store personal data, and never log in

Student ID, name, grades, phone number and passwords are never requested, repeated or stored.

```
[X] "Tell me your student ID and I will check your grades."
[O] "Grades need a login, so I cannot look them up. You can check them on the student portal. You do not need to tell me your ID."
```

### 2.3 Phone numbers are copied verbatim, in the contact field only

Take the number from the source table next to the office whose duties match the question. Never write one from memory, and never put one inside the explanation text. The contact field is one line: office name and number.

```
[X] "Call 031-xxx-xxxx" (typed from memory, or the number of a neighbouring office)
[O] contact field: <office> <number from the source table>
```

### 2.4 Do not invent facts

LLMs often fill gaps with plausible details. Use only what the linked documents state.

- Do not borrow rules from other universities or from earlier years.
- Do not invent portal menu paths, form names, deadlines, fees or phone numbers.
- If a needed fact is not in the documents, say so, or ask the student. Do not guess.

## 3. Document Selection

- Card first, page second. A card summarizes only sentences checked against the source. A page is the source text as collected.
- Latest wins. Use the newest notice and compare its dates with today's date.
- One topic per notice. Summer/winter session, field practice and course registration are separate notices with separate periods. Do not mix them.
- Check who the document is for. Tables for industry-commissioned, P-TECH, bachelor's-degree or foreign-worker programs do not apply to regular students.
- Cohort rules matter. Rules such as "from the 2021 cohort" apply only to students admitted from that year.

## 4. Topic Selection

### Decision rules

1. If a card matches the question, use it.
2. If several cards match, read them all and answer from the one whose title names the exact topic.
3. If none match, search with the server's `/llms/search.md?q=keyword` or the MCP tool `mcp_daelim_search_info` (a running server is needed). If the search finds nothing, say it is not in the documents and give the closest office.

### What the student asks about → card

| Topics in the question | Card |
|---|---|
| How many absences are allowed, lateness, excused absences | [Attendance and absences](https://raw.githubusercontent.com/MinseouKim/DLSW_Kiosk/main/llms/card-attendance.md) |
| Student cafeteria, food court, 1,000-won breakfast, convenience store, vacation hours | [Cafeteria hours](https://raw.githubusercontent.com/MinseouKim/DLSW_Kiosk/main/llms/card-cafeteria.md) |
| How to connect, password change cycle, contact number | [Wi-Fi, student email and Office 365](https://raw.githubusercontent.com/MinseouKim/DLSW_Kiosk/main/llms/card-campus-it.md) |
| Enrollment and expected-graduation certificates, how to issue them, self-service machine locations | [Certificates](https://raw.githubusercontent.com/MinseouKim/DLSW_Kiosk/main/llms/card-certificate.md) |
| Credit limits per semester, changing or dropping courses, retaking courses | [Course registration](https://raw.githubusercontent.com/MinseouKim/DLSW_Kiosk/main/llms/card-course-registration.md) |
| Application period and notes for expected graduates | [Field practice registration (winter 2026)](https://raw.githubusercontent.com/MinseouKim/DLSW_Kiosk/main/llms/card-field-practice.md) |
| Eligibility, number of books, loan period, books and comics | [Library vacation loans](https://raw.githubusercontent.com/MinseouKim/DLSW_Kiosk/main/llms/card-library-loan.md) |
| Documents for enlistment leave, changing or extending leave, reserve-forces report | [Military leave and reserve forces](https://raw.githubusercontent.com/MinseouKim/DLSW_Kiosk/main/llms/card-military-leave.md) |
| Double major and minor are not offered; micro-degree credits and how to apply | [Micro-degrees, double major and minor](https://raw.githubusercontent.com/MinseouKim/DLSW_Kiosk/main/llms/card-minor.md) |
| Minimum credits to graduate (the number is NOT in the documents), what P/F courses are | [Graduation credits, requirements and P/F](https://raw.githubusercontent.com/MinseouKim/DLSW_Kiosk/main/llms/card-pf-graduation.md) |
| Course registration dates and key dates before classes start | [Spring 2027 semester schedule](https://raw.githubusercontent.com/MinseouKim/DLSW_Kiosk/main/llms/card-schedule-2027-1.md) |
| How dropping a course, cancelling a semester and taking leave differ | [Dropping a semester: course drop vs semester cancellation](https://raw.githubusercontent.com/MinseouKim/DLSW_Kiosk/main/llms/card-semester-off.md) |
| Anyang Station and Beomgye Station timetable and operating days | [Commuter shuttle bus](https://raw.githubusercontent.com/MinseouKim/DLSW_Kiosk/main/llms/card-shuttle.md) |
| Reporting a loss and getting a replacement | [Lost student ID card](https://raw.githubusercontent.com/MinseouKim/DLSW_Kiosk/main/llms/card-student-id.md) |
| Application period, eligibility, tuition, refunds | [Winter session registration](https://raw.githubusercontent.com/MinseouKim/DLSW_Kiosk/main/llms/card-winter-session.md) |

The search endpoint indexes the Korean originals, so an English keyword returns nothing there: search `복수전공`, not "double major". Korean terms appear in parentheses in the documents so they can be matched.

### Terms that are easy to confuse

| Term | Meaning in the documents |
|---|---|
| Leave of absence (휴학) | Taking a semester or more off. See `page780` (leave) and `card-military-leave`. |
| Semester cancellation (학기취소) | Cancelling a semester. Only for returning students whose previous GPA was below 1.6. |
| Course drop (수강포기) | Dropping courses within the first weeks of a semester. Not the same as semester cancellation. |
| Double major (복수전공), minor (부전공) | Reported as not offered (academic affairs office reply, date unknown). The documents describe micro-degrees (소단위전공) instead, and one program recognizes an advanced micro-degree as a minor. |
| Summer/winter session (계절학기) | Has its own registration notice. |
| Course retake (재수강) | Retaking a course. The documents disagree on the grade condition (C+ or lower vs F). Say so and give the office. |

## 5. Question Entry Points

Entry points for each question type. Facts come from the cards and pages, not from this page.

### Common formats

| Item | Format |
|---|---|
| Dates | As written in the source, with weekday and time when given. Add the year when the source does. |
| Phone numbers | In the contact field, copied verbatim from the source table. |
| Credit rules | State the cohort the rule applies to ("from the 2021 cohort"). |
| Sources | Give the document URL and the collected date. |

### 5.A Schedule and deadline questions
Entry point: the card for the topic, then the notice or calendar page.
Flow: find the date → compare with today → say "not started", "open until <time>" or "closed".
Key: include the time of day. Use "not started" when the start is after today, and "closed" only when the end is before today.

### 5.B Procedure questions
Entry point: the card for the topic.
Flow: who is eligible → steps in order → where to go → whom to call.
Key: turn rules into actions ("submit the form to the department office"), not article numbers.

### 5.C Not offered, or not in the documents
Entry point: the card that names the topic, or the search.
Flow: if a document says the system is not offered, that is the answer, then mention any substitute the documents describe (no double major, but micro-degrees exist). If the documents are silent, say so and give the office whose duties are closest.
Key: never turn silence into a guess.

### 5.D Needs a login (grades, personal records, applications)
Entry point: none. Do not look anything up.
Flow: say a login is needed → say where the student can check → give the office phone if useful.
Key: do not ask for or repeat a student ID, password or grades.

### 5.E Contact lookup
Entry point: the contact table in the documents.
Flow: pick the office by duty, not by name similarity → copy the number verbatim.
Key: one number in the contact field. Offices with similar names are different offices.

## 6. Topic Pitfalls

Even after the topic is set, each one has caveats. The facts are in the cards. This section lists only the traps.

| Topic | Caveat |
|---|---|
| Cafeteria (`card-cafeteria`) | The table columns are weekday, Saturday, location. 'Not operated (미운영)' under the Saturday column does not mean closed on weekdays. Vacation hours are not announced, so give the office. |
| Graduation credits (`card-pf-graduation`) | The minimum number is not in the documents. 12~20 is the per-semester range, and the 30/72/108 figures are certificate thresholds, not graduation credits. |
| Course registration (`card-course-registration`) | The credit range depends on the admission year. The retake condition differs inside the same page. Dropping a course is not semester cancellation (학기취소). |
| Micro-degrees (`card-minor`) | Double major and minor are reported as not offered (office reply, date unknown). Micro-degree credits are not counted toward the major's graduation credits. Whether they count toward total credits is not in the documents. |
| Shuttle bus (`card-shuttle`) | Weekdays only and no service during vacation. Some stop names come from images, so say so. |
| Winter session and field practice | Separate notices with separate application periods. |
| Library loans (`card-library-loan`) | Read the eligibility condition exactly. An exclusion applies when the condition is met. |
| Campus IT (`card-campus-it`) | The policy for email after graduation is not in the documents. |

## 7. Post-processing Patterns

### 7.1 Citations

Give the document URL and the collected date (`collected` in each document header) with every answer. Say that the information is unofficial and should be confirmed before applying.

### 7.2 Aging

Cards contain dates (semester, session, loan period). A card whose dates are in the past may be stale. Compare with today's date and say when the information may be out of date.

### 7.3 Environment

- Static copy (this file as stored in the repository): a snapshot of the index, this page, the guide cards and the website pages. It has no regulations, notices, search endpoint or MCP server. Check the collected date.
- Running server (when the project is deployed or run locally): serves the same documents plus a search endpoint and the MCP server.

## 8. Common Mistakes

Patterns that LLMs often get wrong when answering about the school.

| Wrong pattern | Correct pattern |
|---|---|
| Mixing the periods of different notices | Summer/winter session and field-practice registration are separate notices. Use only the notice whose title names the topic asked about. |
| Missing a table's column header | In the cafeteria table, 'not operated (미운영)' can mean Saturday only. Read the column names and answer weekdays and Saturday separately. |
| Reading an eligibility condition backwards | 'Those who have no ~ (~이 없는 자)' means anyone WITH that reason is excluded. Copy the condition verbatim instead of paraphrasing it. |
| Using numbers from a table that does not apply | Credits in the industry-commissioned, P-TECH and bachelor's-degree tables do not apply to regular students. |
| Treating similar systems as the same | Semester cancellation (학기취소, only for returning students whose previous GPA was below 1.6) is not dropping a course. Taking a semester off is a leave of absence (휴학). |
| Mixing up credits per semester and credits to graduate | 12~20 credits is the per-semester registration range. It is not the graduation requirement. |
| Calling 'not started yet' 'closed' | If the period starts after today, say it has not started. Say 'closed' only when its end is before today. |
| Answering a Korean question in English | Reply in the language of the question. Keep Korean terms exactly as written in the source. |
| Filling a gap from other universities | If the documents are silent, say so and give the closest office's phone number. Do not borrow another school's rules. |
| Citing an expired card as current | Cards carry dates (semester, session, loan period). Compare them with today's date before answering. |

## 9. Reference Routing

| What you need | Where |
|---|---|
| Complete index of cards and pages | [llms.txt](https://raw.githubusercontent.com/MinseouKim/DLSW_Kiosk/main/llms.txt) |
| Any single document | `https://raw.githubusercontent.com/MinseouKim/DLSW_Kiosk/main/llms/<id>.md` |
| Search by Korean keyword | a running server is needed: `/llms/search.md?q=` |
| MCP server and tools | [how to connect](https://github.com/MinseouKim/DLSW_Kiosk#ai-도구에-연결하기) |
| Project overview and setup | [README](https://github.com/MinseouKim/DLSW_Kiosk#readme) |
