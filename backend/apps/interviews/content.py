"""Fixed interview content: the round structure for each length, the warm-up, and the HR question bank."""

# What each length asks, in order (warm-up → technical → HR). Pitched at freshers: easy and
# medium only, mostly easy — campus interviews test foundations, not advanced material.
STRUCTURE = {
    "short": {"minutes": 30, "coding": ["easy"], "concept": ["easy", "easy", "medium"], "hr": 1},
    "full": {"minutes": 45, "coding": ["easy", "medium"], "concept": ["easy", "easy", "medium", "medium"], "hr": 2},
}
FRESHER_LEVELS = ("easy", "medium")

WARMUP = (
    "Let's start. Tell me about yourself — your background, something you've built that you're proud of, "
    "and what kind of role you're looking for."
)
WARMUP_COMPANY = (
    "Let's start. Tell me about yourself — your background, something you've built that you're proud of, "
    "and why you're interested in the {role} role at {company}."
)

CODING_FOLLOWUP = (
    "Walk me through your solution: what's its time and space complexity, and why? "
    "Is there any input where it would struggle?"
)
CODING_UNSOLVED_FOLLOWUP = (
    "That didn't pass every test. Walk me through your approach, where you think it goes wrong, "
    "and what the time and space complexity would be once it's fixed."
)

HR_BANK = [
    "Tell me about a time you worked in a team and disagreed with someone. How did you handle it?",
    "Describe a project that didn't go to plan. What went wrong, and what did you learn?",
    "What is your biggest strength, and what is one weakness you're actively working on?",
    "Tell me about a time you had to learn something new very quickly. How did you approach it?",
    "Where do you see yourself in three to five years?",
    "Describe a situation where you took the lead without being asked.",
    "How do you handle tight deadlines when several things are due at once?",
    "Tell me about the most challenging bug or technical problem you've solved.",
    "Why should we hire you over other candidates with similar skills?",
    "Tell me about a time you received critical feedback. What did you do with it?",
    "Describe a time you had to explain something technical to someone non-technical.",
    "What motivates you to do your best work?",
]

HR_COMPANY = "Why do you want to join {company}, and what do you know about what the team builds?"
