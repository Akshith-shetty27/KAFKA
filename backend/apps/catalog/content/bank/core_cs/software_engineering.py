"""Software engineering: 40 more questions (SDLC models, agile and Scrum, requirements, testing, Git, design)."""

from . import concept, mcq

QUESTIONS = [
    # ---------------------------------------------------------------- multiple choice
    mcq(
        "se-first-phase-mcq", "First phase of the SDLC",
        "Which phase usually comes first in the software development life cycle?",
        ["Coding", "Testing", "Requirements gathering and analysis", "Deployment"], "C",
        """
        Typical order: **requirements → design → implementation → testing → deployment → maintenance**. A bug
        in the requirements is the cheapest to fix at this stage and the most expensive once it reaches production.
        """,
    ),
    mcq(
        "se-spiral-mcq", "Risk-driven model",
        "Which SDLC model is built around repeated risk analysis in each cycle?",
        ["Waterfall", "Spiral", "V-model", "Big bang"], "B",
        """
        The **spiral model** loops through planning → **risk analysis** → engineering → evaluation, building
        prototypes to reduce the biggest risks first. Suited to large, high-risk projects.
        """,
    ),
    mcq(
        "se-v-model-mcq", "A test phase for every development phase",
        "Which model pairs each development phase with a matching testing phase (e.g. requirements ↔ acceptance testing)?",
        ["Spiral", "V-model", "Scrum", "RAD"], "B",
        """
        In the **V-model**, the left side goes down (requirements, system design, module design, coding) and the
        right side goes up with matching tests (unit, integration, system, acceptance). Test planning starts early.
        """,
    ),
    mcq(
        "se-sprint-length-mcq", "Length of a sprint",
        "How long is a Scrum sprint typically?",
        ["1 day", "1–4 weeks", "3–6 months", "Until the product is finished"], "B",
        """
        A **sprint** is a fixed time-box of **1–4 weeks** (2 weeks is most common) that ends with a usable,
        potentially releasable increment.
        """,
    ),
    mcq(
        "se-scrum-master-mcq", "Removing impediments",
        "Which Scrum role coaches the team on Scrum and removes impediments blocking it?",
        ["Product owner", "Scrum master", "Project manager", "Stakeholder"], "B",
        """
        The **Scrum master** is a servant-leader: facilitates events, removes blockers and protects the team.
        The **product owner** owns the backlog and priorities; the **developers** build the increment.
        """,
    ),
    mcq(
        "se-standup-mcq", "The daily stand-up",
        "What is the purpose of the daily stand-up (daily scrum)?",
        [
            "To report hours worked to management",
            "A short sync on progress toward the sprint goal and any blockers",
            "To design the whole system",
            "To demo work to customers",
        ], "B",
        """
        A ~15-minute daily check: what moved toward the sprint goal, what's next, what's blocking. Detailed
        problem-solving happens afterwards with only the people who need to be there.
        """,
    ),
    mcq(
        "se-retrospective-mcq", "Sprint retrospective",
        "What is a sprint retrospective for?",
        [
            "Showing the finished work to stakeholders",
            "Reviewing how the team worked and agreeing on improvements",
            "Planning the next release date",
            "Assigning blame for bugs",
        ], "B",
        """
        The **retrospective** looks at the *process*: what went well, what didn't, what to change next sprint.
        Showing the product to stakeholders is the **sprint review**.
        """,
    ),
    mcq(
        "se-user-story-mcq", "User story format",
        "Which is a well-formed user story?",
        [
            "Add a forgot-password button",
            "As a registered user, I want to reset my password so that I can log in if I forget it",
            "The system shall use bcrypt",
            "Fix login bug",
        ], "B",
        """
        Format: **As a** ⟨type of user⟩, **I want** ⟨goal⟩ **so that** ⟨benefit⟩. It keeps the focus on who
        needs it and why. Good stories also have **acceptance criteria** and follow INVEST (independent,
        negotiable, valuable, estimable, small, testable).
        """,
    ),
    mcq(
        "se-kanban-wip-mcq", "What Kanban limits",
        "What does a Kanban board explicitly limit?",
        ["The number of developers", "Work in progress in each column", "The sprint length", "The number of bugs"], "B",
        """
        **WIP limits** cap how many items can be in a stage (e.g. "In review: max 3"). Finishing work before
        starting more exposes bottlenecks and improves flow. Kanban has no fixed sprints.
        """,
    ),
    mcq(
        "se-nonfunctional-mcq", "Functional or non-functional?",
        "\"The search page must load in under 2 seconds\" is a…",
        ["Functional requirement", "Non-functional requirement", "User story", "Test case"], "B",
        """
        It describes **how well** the system works (performance), not **what** it does — a **non-functional**
        requirement. Others: security, availability, scalability, usability. "Users can search by name" is functional.
        """,
    ),
    mcq(
        "se-unit-test-mcq", "Testing one function in isolation",
        "A test that checks a single function or class in isolation, with its dependencies replaced by fakes, is a…",
        ["Unit test", "Integration test", "System test", "Acceptance test"], "A",
        """
        **Unit tests** are small, fast and numerous. Integration tests check that parts work together; system
        tests check the whole application; acceptance tests check it meets the customer's needs.
        """,
    ),
    mcq(
        "se-black-box-mcq", "Testing without seeing the code",
        "Designing tests only from the requirements and inputs/outputs, without looking at the code, is…",
        ["White-box testing", "Black-box testing", "Unit testing", "Code review"], "B",
        """
        **Black-box** testing treats the system as a box: given input → expected output. Techniques include
        equivalence partitioning and boundary value analysis. White-box testing uses the code's structure.
        """,
    ),
    mcq(
        "se-boundary-values-mcq", "Boundary value analysis",
        "An input field accepts ages 18 to 60. Which set of values best follows boundary value analysis?",
        ["30, 40, 50", "17, 18, 60, 61", "0, 100", "18 only"], "B",
        """
        Bugs cluster at the edges (`>` vs `>=`), so test **just below, at, and just above** each boundary:
        17 (reject), 18 (accept), 60 (accept), 61 (reject).
        """,
    ),
    mcq(
        "se-equivalence-partitioning-mcq", "Equivalence partitioning",
        "Splitting inputs into groups that should behave the same, and testing one value from each group, is called…",
        ["Boundary value analysis", "Equivalence partitioning", "Mutation testing", "Smoke testing"], "B",
        """
        For ages 18–60 there are three partitions: below 18 (invalid), 18–60 (valid), above 60 (invalid). One
        test per partition (e.g. 10, 35, 70) covers them with few tests; boundary analysis then adds the edges.
        """,
    ),
    mcq(
        "se-smoke-test-mcq", "Quick check of a new build",
        "A quick test that the main functions of a new build work at all, before deeper testing, is…",
        ["Regression testing", "Smoke testing", "Load testing", "Acceptance testing"], "B",
        """
        **Smoke testing** ("does it catch fire when switched on?") — can you log in, does the home page load?
        If it fails, the build is rejected without wasting time on detailed tests.
        """,
    ),
    mcq(
        "se-uat-mcq", "Testing by the client",
        "Testing done by the customer or end users to decide whether to accept the software is…",
        ["Unit testing", "Integration testing", "User acceptance testing (UAT)", "Alpha testing by developers"], "C",
        """
        **UAT** is the last check: real users try real scenarios against the business requirements before
        release. (Alpha testing happens in-house; beta testing with real users in their own environment.)
        """,
    ),
    mcq(
        "se-mock-mcq", "Fake dependency that records calls",
        "In a unit test, an object that replaces a real dependency (like an email service) and lets you check it was called correctly is a…",
        ["Mock", "Fixture", "Assertion", "Breakpoint"], "A",
        """
        A **mock** stands in for the dependency and records interactions (`email.send` called once with this
        address). **Stubs** just return canned answers. Both keep unit tests fast and isolated.
        """,
    ),
    mcq(
        "se-tdd-mcq", "The TDD cycle",
        "What is the order of the test-driven development (TDD) cycle?",
        [
            "Write code, write tests, refactor",
            "Write a failing test, make it pass, refactor (red, green, refactor)",
            "Refactor, test, release",
            "Design, code, test at the end",
        ], "B",
        """
        **Red** — write a small test that fails. **Green** — write the simplest code that passes it.
        **Refactor** — clean up with the tests as a safety net. Repeat.
        """,
    ),
    mcq(
        "se-git-pull-mcq", "What git pull does",
        "`git pull` is equivalent to…",
        ["git push + git merge", "git fetch + git merge (or rebase)", "git clone", "git commit + git push"], "B",
        """
        `git pull` = **fetch** the remote's new commits, then **merge** them into your branch (or rebase with
        `--rebase`). `git fetch` alone only downloads and changes nothing in your working branch.
        """,
    ),
    mcq(
        "se-git-revert-mcq", "Undoing a pushed commit",
        "A bad commit has already been pushed to a shared branch. What is the safe way to undo it?",
        ["git reset --hard and force-push", "git revert <commit>", "Delete the repository", "git stash"], "B",
        """
        `git revert` creates a **new commit** that undoes the change, so history stays intact for everyone.
        `reset` + force-push rewrites shared history and breaks teammates' clones.
        """,
    ),
    mcq(
        "se-semver-mcq", "Semantic versioning",
        "A library at version 2.4.1 adds a new, backward-compatible feature. What should the next version be?",
        ["2.4.2", "2.5.0", "3.0.0", "2.4.1-new"], "B",
        """
        **MAJOR.MINOR.PATCH**: breaking change → bump MAJOR (3.0.0); new compatible feature → MINOR (**2.5.0**,
        patch resets to 0); bug fix only → PATCH (2.4.2).
        """,
    ),
    mcq(
        "se-technical-debt-mcq", "Technical debt",
        "\"Technical debt\" refers to…",
        [
            "Money owed to software vendors",
            "The future cost of rework caused by choosing a quick solution now",
            "The number of open bugs",
            "Unpaid developer overtime",
        ], "B",
        """
        Shortcuts (no tests, copy-pasted code, hard-coded values) save time now but charge "interest": every
        later change is slower and riskier until you "repay" by refactoring.
        """,
    ),
    mcq(
        "se-coupling-goal-mcq", "Good modular design",
        "Good modular design aims for…",
        ["High coupling, low cohesion", "Low coupling, high cohesion", "High coupling, high cohesion", "Low coupling, low cohesion"], "B",
        """
        **Low coupling** — modules depend on each other as little as possible. **High cohesion** — everything in
        a module belongs together. Then a change stays local and modules are easy to test and reuse.
        """,
    ),
    mcq(
        "se-cyclomatic-mcq", "Cyclomatic complexity",
        "A function has two separate `if` statements (no `else if`, no loops). What is its cyclomatic complexity?",
        ["1", "2", "3", "4"], "C",
        """
        Cyclomatic complexity = **number of decision points + 1** = 2 + 1 = **3**. It's the number of linearly
        independent paths, and a lower bound on the tests needed for full branch coverage.
        """,
        "medium",
    ),
    mcq(
        "se-mvc-mcq", "MVC: handling input",
        "In the Model–View–Controller pattern, which part receives user input and decides what to update?",
        ["Model", "View", "Controller", "Database"], "C",
        """
        **Controller** handles input and calls the model; **Model** holds data and business rules; **View**
        displays the model. Separating them lets you change the UI without touching the business logic.
        """,
    ),
    # ---------------------------------------------------------------- explain in your own words
    concept(
        "se-sdlc-phases", "The SDLC phases",
        "Describe the phases of the software development life cycle.",
        """
        1. **Requirements** — find out what users and the business need; write them down.
        2. **Design** — architecture, database schema, APIs, UI.
        3. **Implementation** — write the code (with code review).
        4. **Testing** — unit, integration, system and acceptance testing.
        5. **Deployment** — release to production.
        6. **Maintenance** — fix bugs, add features, keep it running.

        Waterfall does these once in order; agile repeats all of them in short iterations.
        """,
    ),
    concept(
        "se-scrum-framework", "Scrum: roles, events and artifacts",
        "Explain the Scrum framework — its roles, events and artifacts.",
        """
        - **Roles** — *Product owner* (what to build, owns the backlog), *Scrum master* (process coach, removes
          blockers), *Developers* (build it; self-organising).
        - **Events** — *Sprint* (1–4 weeks), *Sprint planning* (pick the work and the sprint goal), *Daily scrum*
          (15-minute sync), *Sprint review* (demo to stakeholders), *Retrospective* (improve the process).
        - **Artifacts** — *Product backlog* (prioritised list of everything wanted), *Sprint backlog* (this
          sprint's items and plan), *Increment* (the working product at the end of the sprint, meeting the
          **definition of done**).
        """,
    ),
    concept(
        "se-functional-vs-nonfunctional", "Functional vs non-functional requirements",
        "What is the difference between functional and non-functional requirements? Give examples.",
        """
        - **Functional** — *what* the system does: features and behaviour.
          "Users can reset their password by email." "An order total includes GST."
        - **Non-functional** — *how well* it does it: quality attributes.
          Performance ("search returns in < 2 s"), security ("passwords are hashed"), availability ("99.9%
          uptime"), scalability, usability, maintainability.

        Non-functional requirements are easy to forget but often drive the architecture.
        """,
    ),
    concept(
        "se-verification-vs-validation", "Verification vs validation",
        "What is the difference between verification and validation?",
        """
        - **Verification** — "Are we building the product **right**?" Does it match the specification?
          Mostly static: reviews, walkthroughs, inspections, plus testing against the spec.
        - **Validation** — "Are we building the **right** product?" Does it meet the user's real needs?
          Dynamic: running the software, acceptance testing with users.

        A system can pass verification (exactly as specified) and still fail validation (the spec was wrong).
        """,
    ),
    concept(
        "se-black-vs-white-box", "Black-box vs white-box testing",
        "Compare black-box and white-box testing.",
        """
        | | Black-box | White-box |
        |---|---|---|
        | Based on | Requirements, inputs and outputs | Internal code and logic |
        | Tester needs code? | No | Yes |
        | Techniques | Equivalence partitioning, boundary values, decision tables | Statement, branch and path coverage |
        | Finds | Missing or wrong features | Untested paths, dead code, logic errors |

        **Grey-box** mixes both: some knowledge of internals (e.g. the database schema) to design better
        black-box tests.
        """,
    ),
    concept(
        "se-test-pyramid", "The test pyramid",
        "What is the test pyramid and why is it shaped that way?",
        """
        - **Bottom — many unit tests**: fast, cheap, pinpoint failures.
        - **Middle — fewer integration tests**: components together (API + database).
        - **Top — few end-to-end / UI tests**: whole user flows through the real UI; slow and brittle.

        The higher the level, the slower, costlier and flakier the tests, so you want most checks low down.
        An "ice-cream cone" (mostly manual and UI tests) gives slow feedback and fragile suites.
        """,
    ),
    concept(
        "se-git-workflow", "A team Git workflow",
        "Describe how a team typically uses Git branches and pull requests.",
        """
        1. `main` is always releasable and protected.
        2. For each task, create a **feature branch** from `main` (`feature/password-reset`).
        3. Make small, focused commits with clear messages.
        4. Push and open a **pull request**; CI runs tests and linting automatically.
        5. Teammates **review**; you address comments.
        6. Merge (merge commit or squash), delete the branch, and deploy.

        Keep branches short-lived to avoid painful merge conflicts; update from `main` regularly.
        """,
    ),
    concept(
        "se-code-review", "Code review",
        "Why do teams do code reviews, and what should a reviewer look for?",
        """
        **Why:** catch bugs early, share knowledge (more than one person understands each part), keep a consistent
        style, mentor juniors.

        **Look for:**

        - Correctness — edge cases, error handling, off-by-one errors.
        - Design — is it in the right place, too complex, duplicated?
        - Readability — names, small functions, comments explaining *why*.
        - Tests — are the important paths covered?
        - Security and performance — injection, secrets in code, N+1 queries.

        Be specific and kind; review the code, not the person. Keep pull requests small so reviews stay thorough.
        """,
    ),
    concept(
        "se-refactoring", "Refactoring",
        "What is refactoring, and when should you do it?",
        """
        **Refactoring** changes the code's **structure without changing its behaviour** — renaming, extracting a
        function, removing duplication, splitting a large class.

        When: before adding a feature to messy code ("make the change easy, then make the easy change"), when
        you spot a **code smell** (long method, duplicated code, huge class, long parameter list), or in the
        refactor step of TDD.

        Rule: have **tests** first, and refactor in small steps, running the tests after each.
        """,
    ),
    concept(
        "se-monolith-vs-microservices", "Monolith vs microservices",
        "Compare a monolithic architecture with microservices.",
        """
        - **Monolith** — one codebase deployed as one unit. Simple to develop, test and deploy early on; calls
          between parts are plain function calls. As it grows, builds slow down, teams step on each other, and
          you must scale the whole thing together.
        - **Microservices** — many small services, each owning one business capability and its own data,
          talking over the network (HTTP, queues). Independent deploys and scaling, teams own services — but
          you get distributed-system problems: network failures, data consistency, monitoring, more operations work.

        Most products should start as a well-structured monolith and split out services when there's a clear need.
        """,
        "medium",
    ),
    concept(
        "se-mvc-pattern", "The MVC pattern",
        "Explain the Model–View–Controller pattern with an example.",
        """
        - **Model** — data and business rules (an `Order` with its items and total calculation).
        - **View** — what the user sees (the order page).
        - **Controller** — receives the request ("place order"), calls the model, picks the view to render.

        Flow: user clicks → controller → model updates → view shows the new state.

        Benefits: separation of concerns, so the UI can change without touching business logic, and models can
        be tested without a UI. Django calls it MTV (model–template–view), but the idea is the same.
        """,
    ),
    concept(
        "se-technical-debt", "Managing technical debt",
        "What is technical debt, where does it come from, and how do teams manage it?",
        """
        **Technical debt** is the extra future work caused by choosing a quick or imperfect solution now —
        like a loan: fast today, interest (slower changes, more bugs) later.

        Sources: deadline shortcuts, missing tests, outdated dependencies, copy-paste code, unclear design,
        requirements that changed.

        Managing it: make it visible (track it in the backlog), reserve time each sprint for paying it down,
        refactor while touching code ("leave it cleaner than you found it"), and avoid taking it on unknowingly
        through code review and tests. Some debt is a fine deliberate trade-off — the problem is ignoring it.
        """,
    ),
    concept(
        "se-bug-life-cycle", "The bug life cycle",
        "Describe the life cycle of a bug (defect).",
        """
        **New** (reported) → **Assigned** (to a developer) → **Open** (being worked on) → **Fixed** →
        **Retest** (tester checks the fix) → **Verified** → **Closed**.

        Side paths: **Rejected** (not a bug), **Duplicate**, **Deferred** (fix later), and **Reopened** if the
        retest fails. A good bug report has steps to reproduce, expected vs actual result, environment and
        screenshots or logs.
        """,
    ),
    concept(
        "se-severity-vs-priority", "Severity vs priority",
        "What is the difference between bug severity and bug priority? Give an example of each combination.",
        """
        - **Severity** — how bad the **impact** on the system is (set mostly by testers).
        - **Priority** — how **soon** it must be fixed (set by the product owner / business).

        Examples:

        - High severity, high priority — payment fails for everyone.
        - High severity, low priority — app crashes on a rarely used legacy export.
        - Low severity, high priority — company logo misspelled on the home page.
        - Low severity, low priority — a slightly misaligned icon in settings.
        """,
    ),
    concept(
        "se-story-points", "Estimation with story points",
        "What are story points and why do agile teams estimate with them instead of hours?",
        """
        **Story points** are a *relative* measure of effort, complexity and uncertainty — "this is about twice
        as big as that" — often on a Fibonacci-like scale (1, 2, 3, 5, 8, 13). Teams estimate together, e.g.
        with **planning poker**, and discuss when estimates differ.

        Why not hours: people are better at comparing than predicting absolute time, points don't depend on who
        does the work, and **velocity** (points finished per sprint) turns them into forecasts. Large numbers
        signal the story should be split.
        """,
    ),
]
