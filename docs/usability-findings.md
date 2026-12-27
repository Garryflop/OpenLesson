# Findings of the usability test with the client

**Date:** 11 December 2026. **Client:** Academic-Methodological Department (UMO), Astana IT University.
**Build:** the platform with an invented data set: no real teachers, lessons or reviews were shown.

This page keeps only what matters for the product. The recordings stay with the team and are not published. The people who took part are described by their role.

## 1. Goal and format

The goal was to see whether the department can work with the platform on its own, and whether the platform follows the real order of work on an open lesson.

| Role | What was tried |
| --- | --- |
| Methodist | Home page, schedule, control of deadlines, attendance sheet, reviews and their AI summary |
| Teacher | Own open lesson, materials, reviews received from colleagues |
| Administrator | Settings, deadlines, reminders, poster |

## 2. Limits of this test

The session did not follow the protocol from the [evaluation plan](evaluation-plan.md), so the results are qualitative.

- The client looked through the platform together with the team and talked about it. The prepared scenarios were not completed one by one without help.
- Time on task, the number of errors and the SUS score **were not measured**. The targets for usability in the evaluation plan (criterion K-06) are therefore still open.
- One department took part. Teachers who do not work in the department have not tested the platform yet.
- The phone version was not tested as a separate task.

What the test does give is a list of mismatches between the platform and the work of the department, stated by its future users.

## 3. Findings and decisions

| # | Finding | Decision | Issue |
| --- | --- | --- | --- |
| 1 | The methodist sees the section "My open lesson" although this role does not give lessons | Every role sees only its own sections and buttons | DIP-53 |
| 2 | Deadlines and reminders belong to the methodist, not only to the administrator | The methodist can change the deadlines, the rest of the settings stays with the administrator | DIP-53 |
| 3 | The AI summary of the reviews is a working tool of the department, the teacher does not need it | The summary is hidden from the teacher | DIP-53 |
| 4 | The three numbers on the home page are not clear: are they about reviews or about materials | Every number has a full name, a short explanation and a link to the list behind it | DIP-54 |
| 5 | Reviews have to go through the department first, and only then to the teacher. The department does not edit them | The methodist accepts a review or returns it to the author with a comment, then sends all of them together | DIP-55 |
| 6 | The department needs proof that the teacher has read every review | The mark "Read" on each review and on the conclusion, with reminders and a list of those who have not done it | DIP-55 |
| 7 | The conclusion on a lesson is written by the methodist. It is late because the reviews are collected by hand | A conclusion form on the lesson page with a draft from the AI summary | DIP-55 |
| 8 | The conclusion is needed as a document | Export to PDF and Word in the layout of the department | DIP-56 |
| 9 | The poster should look different by season and on holidays | Five themes chosen by the lesson date: autumn, winter, New Year, spring, Nauryz | DIP-57 |

## 4. What was confirmed

- The paper attendance sheet is enough. QR check-in and registration in advance are not needed, they stay switched off.
- The department is ready to keep the schedule in the Excel template of the platform. Rooms and times are known at the beginning of a trimester.
- One poster template for the whole university is better than individual posters with photos of teachers.

## 5. Open questions

| Question | Why it matters | Next step |
| --- | --- | --- |
| The department rates a lesson on a 3-point scale, the platform uses 5 points | It changes the form, the average score and the analytics | Wait for the official review form from the department, do not change the scale before that |
| Teachers need a guide in Kazakh, Russian and English | It was asked for by the department | Write it after the changes of this round are merged |
| Is the new order of work clear without help | This test did not measure it | Repeat the scenarios by the protocol, with time on task and SUS |

## 6. Effect on the requirements

Two requirements described the old order of work and have to be updated: the teacher no longer sees a review right after it is submitted, and the teacher no longer receives the AI summary. New requirements are needed for the check by the methodist, the conclusion, the mark "Read" and the poster themes.

Related documents: [requirements](requirements.md), [evaluation plan](evaluation-plan.md), [evidence of relevance](relevance.md).
