# Appendix B - Methodology and Use of AI

This appendix explains how the team produced this document and the code demonstrated for D3, and in particular how it used an AI assistant. It is meant to be transparent about the process, and to explain why the document is as detailed as it is. The process is the one already used and described for D2.

## 1. Approach: discussion first, writing second

We centred the work on **discussion, brainstorming and research** rather than on writing directly. The team met, talked through the D3 handout, went over the safety-critical functions of both parts, how each of them could fail, what to test and how, how to connect the ADC to the Monitoring System, and what went wrong when we did, and made decisions out loud: failure modes and safety requirements, coverage criteria, what is in and out of the integration, and how to handle the gaps between the ADC and the interface contract.

## 2. Workflow for the document

| Step | Who | What |
| --- | --- | --- |
| 1. Discussion | Team | Brainstorming and research sessions on the hazards, the tests, the integration and the ethics questions. The audio of these discussions was **recorded**. |
| 2. First synthesis | AI | The recordings were given to the AI, which transcribed, structured and formatted everything said into a first version of the sections: FMEA tables, safety requirements, testing plans, integration report, ethics reflection, assumptions and decisions. |
| 3. Team review and extension | Team | We took this first version and made it ours: we added failure modes, test cases, problems and decisions, corrected what did not reflect our intent, and dropped what did not belong. |
| 4. AI review and suggestions | AI | The AI reviewed the whole document and gave us leads: what we might have forgotten, what could be improved, what was not precise enough, and what we had missed in the handout and the lectures. |
| 5. Team decisions on the feedback | Team | We read all of the AI's feedback ourselves and decided, item by item, what we wanted changed and what we did not. Nothing was applied automatically. |
| 6. Consistency pass | AI, checked by the team | We went back to the AI to format the final files and check consistency across them: identifiers (F, SR, T, D3-A, D3-D), cross-references between sections, the traces of every test, and the observed results against the actual test runs. |
| 7. Final full read-through | Team | At the end, we re-read the whole document from A to Z to check that it matches everything we wanted. |

## 3. Code (Deliverable 3)

The AI was also used as a coding assistant for the integration code and the tests: the ADC network adapter that speaks the interface contract, the changes to both parts that the integration required, and the unit and end-to-end tests. The team decided what had to change and why (gap analysis, decisions D3-D-01 to D3-D-12), reviewed every change before merging it, and ran the tests of both parts; the observed results and coverage figures of section 3 come from these runs. For the demonstration, every member must be able to explain every module, including the parts written with the assistant.

## 4. Why the document is so detailed

The amount of content comes from this process. Everything said during the discussions was captured and synthesized by the AI, so the first version was far more exhaustive than what we would have written by hand in the same time. We then enriched it instead of starting from a blank page. The level of detail (many failure modes, test cases, decisions and traceability links) is the result of that combination.

## 5. Role of the AI, and responsibility of the team

- **What the AI did**: synthesize our recorded discussions, structure and format the document, suggest improvements (omissions, imprecise points, missed instructions), check mechanical consistency (numbering, cross-references, test traces), and write code and tests under the team's direction.
- **What the team did**: all the reasoning behind the content. The failure modes, the safety requirements, the choice of coverage criteria, the integration plan, the account of what went wrong and the ethical positions come from our discussions; the team also added and corrected content after the first synthesis, validated or rejected each suggestion made by the AI, reviewed the code, ran the tests, and re-read the final result in full.
- **Responsibility**: the team owns the content of this document and the code, and is responsible for them. The AI was a synthesis, verification and coding tool, not the source of the decisions.
