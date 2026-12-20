# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Delegated: Django with PostgreSQL, pages rendered on the server, hosted in an India region.

Why: the people who run Setu day to day are non-developers, and Django's built-in admin gives them an operations console for schools, funders and complaints with little extra code. Django's translation system handles Hindi, Marathi and English. Server-rendered pages stay light on low-end Android phones and slow connections. Hosting in India keeps student data in the country.

## Users

Five groups use Setu. When their needs conflict, the operations team's ease comes first.

- **Operations team (primary).** Apurva's father (a retired government officer) and aunt (a government teacher). They onboard schools and funders, check funder details, follow up on payments that families say never arrived, and answer phone calls from families. Neither is a developer. They work mostly in Hindi or Marathi, and may prefer larger text.
- **Students and parents.** Class 9 to 12 students in Bihar and Maharashtra, often first-generation learners, often on a parent's shared Android phone with limited data. Parents give consent by OTP and confirm when money arrives.
- **Teachers.** One nodal teacher per school checks each applicant against the school register, writes a short recommendation and nominates students. They are busy, so checking one student must take under 5 minutes.
- **Reviewers.** Volunteers or panel members who score applications against a rubric, often with names hidden.
- **Funders.** Families, alumni groups, local clubs and small trusts, and later company CSR teams. They create a scholarship, choose winners and record payments.

## Product Purpose

Setu connects scholarship funders with Class 9 to 12 students whose details have been checked by their own school. It runs the whole cycle: the funder publishes a scholarship, students apply, the school checks them, reviewers give marks, the funder awards and pays, and the family confirms the money arrived.

Success means two things. Verified students receive scholarships they would not otherwise have heard of, and funders can see that every rupee reached a real, eligible student.

## Positioning

Every application is checked by a teacher at the student's own school before anyone scores it, and every payment is confirmed by the family. Buddy4Study, KindCircle and Vidyasaarathi list scholarships and manage disbursal, but none of them uses a school and teacher layer to check applicants.

Setu is a non-profit.

## Operating Context

- Pilot districts are in Bihar and Maharashtra, starting from fewer than 10 schools the founder knows personally. The first scholarship goes live by April 2027.
- Schools are identified by UDISE+ code. Student marksheets and APAAR IDs can come from the family's DigiLocker, with upload as a fallback.
- Each scholarship sets its own rules (classes, states, income limit, minimum marks, girls only), its own question for students, and whether it is open to all eligible students or only to students nominated by teachers.
- Money reaches families in one of two ways, chosen per scholarship. Either the funder pays directly and records the bank reference (UTR), or the funder gives through KindCircle (Buddy4Study's "virtual NGO"), which issues 80G receipts and pays out. The KindCircle arrangement is still being agreed by phone.
- Students submit written answers in any of the three languages, an optional video of up to 2 minutes, and may be interviewed. There are no timed tests.

## Capabilities and Constraints

- Under the DPDP Act, everyone under 18 is a child. A parent must give verifiable consent before any of a student's data is processed, and that obligation applies from 13 May 2027. Caste, income, disability and religion are sensitive fields, hidden in blind review. The platform shows no ads to minors and does not track their behaviour.
- The interface works in English, Hindi and Marathi. Programme content is in whatever language the funder writes.
- Terms used in the product: scholarship (not "programme" in user-facing copy), school check, nominate, recommendation, award, waiting list, bank reference (UTR), family confirms receipt.
- **Undecided:**
  - KindCircle's fees, whether it can accept CSR funds, and how it shares data
  - who owns the hosting account and domain
  - which districts the pilot covers
  - how many funders are committed and how much money they will give
  - whether there will be a separate admin screen for the operations team (proposed)

## Brand Commitments

- Working name "Setu" (सेतु, "bridge"). It has not been confirmed as the final name.
- Copy uses plain words that a first-time internet user or a retired official would use. Buttons say exactly what they do ("Details are correct", "Record payment").

## Evidence on Hand

- A clickable prototype covering all four journeys, using fictional sample data: https://claude.ai/artifact/A4N5b4sr5Hz29dGUtMPfux
- A PRD with a market review: https://claude.ai/artifact/QxPWf6odmdAgiPJB4iKHET
- There are no real students, funders, testimonials, impact figures or school partnerships on record yet. Do not invent them. The names, schools and scholarships in the prototype are fictional.

## Product Principles

1. **The people running Setu come first.** Every screen should be operable by a retired official or a teacher without training, in their own language.
2. **Checked before scored.** No application reaches a reviewer until a school has confirmed it.
3. **Money is proven, not assumed.** A payment counts as complete only when the family confirms it.
4. **Collect only what the scholarship needs.** Treat every child's data as borrowed from the family.
5. **Funders own their process.** The rules, questions, stages and payment route for each scholarship are the funder's to set.

## Accessibility & Inclusion

- Every screen is in English, Hindi and Marathi, with the language switch one tap away.
- Text can be enlarged in three steps, and nothing breaks at the largest size. Buttons and other tap targets are at least 44 px.
- Pages must work on a 2 GB RAM Android phone over 3G. Uploads can resume after a dropped connection.
- Aim for WCAG 2.1 AA: visible keyboard focus, enough contrast in light and dark modes, and errors that say what to fix.
