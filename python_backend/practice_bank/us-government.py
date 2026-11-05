PROBLEMS = [
    # ---------------- Unit 1: Foundations of American Democracy ----------------
    {
        "id": "gov-1-checks-balances",
        "unit": "us-government-1",
        "topic": "checks and balances separation of powers",
        "level": 1,
        "problem": "Describe one check that each branch has on another branch: one the President has on Congress, one Congress has on the federal courts, and one the courts have on Congress. Then explain why the framers included checks and balances, referring to Federalist No. 51.",
        "answer": "President on Congress: veto of bills. Congress on the courts: the Senate confirms (or rejects) judicial nominees; Congress can also impeach and remove judges, create lower courts, or pass new laws or propose amendments after a ruling. Courts on Congress: judicial review, declaring laws unconstitutional (Marbury v. Madison). Federalist 51 argues that 'ambition must be made to counteract ambition': giving each branch the means to resist the others prevents any one branch, or a faction controlling it, from becoming tyrannical.",
    },
    {
        "id": "gov-1-federalism-powers",
        "unit": "us-government-1",
        "topic": "federalism enumerated reserved concurrent powers",
        "level": 2,
        "problem": "Classify each power as enumerated (national), reserved (state) or concurrent, and name the constitutional basis for the reserved category: (a) coining money, (b) issuing driver's licenses, (c) collecting taxes, (d) declaring war, (e) running elections. What happens when a valid federal law conflicts with a state law?",
        "answer": "(a) Enumerated (Article I, Section 8). (b) Reserved. (c) Concurrent. (d) Enumerated. (e) Reserved (states administer elections, within constitutional limits). Reserved powers come from the Tenth Amendment: powers not delegated to the national government nor prohibited to the states are reserved to the states or the people. In a conflict, the supremacy clause (Article VI) makes the valid federal law prevail.",
    },
    # ---------------- Unit 2: Interactions Among Branches ----------------
    {
        "id": "gov-2-bill-to-law",
        "unit": "us-government-2",
        "topic": "how a bill becomes law veto override committees",
        "level": 1,
        "problem": "Trace a bill from introduction in the House to becoming law. Explain where most bills die, what must be true before the bill goes to the President, and what Congress can do if the President vetoes it.",
        "answer": "A member introduces the bill; it is referred to a committee (and subcommittee) for hearings and markup, which is where most bills die. In the House, the Rules Committee sets terms of debate and the full House votes (simple majority). The Senate must also pass it (a filibuster can require 60 votes for cloture). Both chambers must pass identical text (through a conference committee or by one chamber accepting the other's version). The President can sign it into law or veto it; Congress can override a veto with a two-thirds vote in both the House and the Senate. (If Congress adjourns within 10 days and the President does not sign, it is a pocket veto.)",
    },
    {
        "id": "gov-2-judicial-review-scenario",
        "unit": "us-government-2",
        "topic": "judicial branch judicial review checks on the courts",
        "level": 3,
        "problem": "The Supreme Court rules that part of a federal law violates the First Amendment. Explain the power the Court used and its origin, and describe two ways Congress or the President could respond within the constitutional system.",
        "answer": "Judicial review: the power to declare laws or executive actions unconstitutional, established in Marbury v. Madison (1803) and defended in Federalist No. 78. Responses: Congress can rewrite the law to address the Court's objections; Congress and the states can propose and ratify a constitutional amendment; the President can nominate, and the Senate confirm, new justices with different views as vacancies occur; Congress can change the Court's appellate jurisdiction. Any two well-explained responses are correct.",
    },
    # ---------------- Unit 3: Civil Liberties and Civil Rights ----------------
    {
        "id": "gov-3-selective-incorporation",
        "unit": "us-government-3",
        "topic": "selective incorporation Fourteenth Amendment McDonald",
        "level": 2,
        "problem": "Explain the doctrine of selective incorporation. How did McDonald v. Chicago (2010) apply it, and how did the outcome differ from District of Columbia v. Heller (2008)?",
        "answer": "Originally the Bill of Rights limited only the national government (Barron v. Baltimore, 1833). Selective incorporation is the process by which the Supreme Court, case by case, uses the due process clause of the Fourteenth Amendment to apply rights in the Bill of Rights to state and local governments. In McDonald v. Chicago, the Court held that the Second Amendment right to keep and bear arms for self-defense applies to the states, striking down Chicago's handgun ban. Heller had recognized the individual right but applied only to the federal government (D.C. is a federal district); McDonald incorporated it against states and cities.",
    },
    {
        "id": "gov-3-gideon",
        "unit": "us-government-3",
        "topic": "rights of the accused Gideon v. Wainwright due process",
        "level": 1,
        "problem": "In Gideon v. Wainwright (1963), what right was at issue, what did the Court decide, and why is the case an example of selective incorporation?",
        "answer": "The Sixth Amendment right to counsel. Clarence Gideon was denied a lawyer in a Florida felony trial because he could not afford one. The Court ruled unanimously that states must provide an attorney to defendants in felony cases who cannot afford one. It is selective incorporation because the Court used the Fourteenth Amendment's due process clause to apply a Bill of Rights guarantee to the states.",
    },
    # ---------------- Unit 4: American Political Ideologies and Beliefs ----------------
    {
        "id": "gov-4-socialization",
        "unit": "us-government-4",
        "topic": "political socialization generational life-cycle effects",
        "level": 1,
        "problem": "Name three agents of political socialization and explain how one of them shapes political attitudes. Then distinguish a generational effect from a life-cycle effect with an example of each.",
        "answer": "Agents: family, schools, peers, media, religious institutions, civic and social organizations (any three). Example: family is usually the earliest and strongest influence, as children often adopt their parents' party identification and core values. Generational effect: a major event experienced by a whole age cohort shapes that cohort's views for life (for example people who came of age during the Great Depression or after the September 11 attacks). Life-cycle effect: attitudes change as individuals move through life stages (for example priorities on issues like taxes, schools or retirement benefits shifting as people work, raise children or retire).",
    },
    {
        "id": "gov-4-polling",
        "unit": "us-government-4",
        "topic": "public opinion polls random sample margin of error",
        "level": 2,
        "problem": "A poll of 1,000 randomly selected likely voters finds 52% support for a ballot measure, with a margin of error of ±3 percentage points. (a) What range of support is consistent with this poll? (b) Can the poll tell us the measure will pass? (c) Why would an opt-in online poll of 50,000 people be less reliable?",
        "answer": "(a) 49% to 55%. (b) No: the interval includes values below 50%, so the result is within the margin of error (a statistical tie); also opinions can change before the vote and turnout may differ. (c) An opt-in poll is not a random sample; people who choose to respond can differ systematically from the population (self-selection bias), and a larger sample does not fix bias.",
    },
    # ---------------- Unit 5: Political Participation ----------------
    {
        "id": "gov-5-electoral-college",
        "unit": "us-government-5",
        "topic": "Electoral College winner-take-all 270",
        "level": 2,
        "problem": "(a) How is the number of electors for each state determined, and why does a candidate need 270 electoral votes? (b) Explain how the winner-take-all system can allow a candidate to win the presidency while losing the national popular vote. (c) What happens if no candidate gets 270?",
        "answer": "(a) Each state gets electors equal to its House seats plus its two Senate seats; D.C. gets 3 (23rd Amendment), for 538 total. A majority of 538 is 270. (b) In 48 states and D.C., the statewide popular-vote winner gets all of the state's electors (Maine and Nebraska allocate by congressional district). Winning many states by narrow margins while losing others by large margins can produce an electoral majority with fewer total popular votes. (c) Under the 12th Amendment the House of Representatives chooses the President from the top three candidates, with each state delegation casting one vote; the Senate chooses the Vice President.",
    },
    {
        "id": "gov-5-linkage",
        "unit": "us-government-5",
        "topic": "linkage institutions parties interest groups media elections",
        "level": 1,
        "problem": "What is a linkage institution? Explain how political parties and interest groups each connect citizens to government, and identify one difference between them.",
        "answer": "Linkage institutions are channels that connect citizens' preferences to government policymakers: political parties, interest groups, elections and the media. Parties recruit and nominate candidates, mobilize voters, and organize government (for example majority control of Congress). Interest groups represent people who share a specific concern and influence policy by lobbying, testifying, filing amicus briefs, and supporting campaigns. Key difference: parties try to win elections and control government across many issues; interest groups usually focus on narrower policy goals and do not run their own candidates.",
    },
]
