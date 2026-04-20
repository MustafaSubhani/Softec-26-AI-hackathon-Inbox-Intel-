"""
Inbox Intel - Pipeline Integration Test
Run from the backend directory:
    python -m pytest tests/test_pipeline.py -v -s
Or standalone:
    python tests/test_pipeline.py
"""

import asyncio
import json
import sys
import os
from datetime import datetime
from pathlib import Path

# Make sure app is importable when run from backend/
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.services.pipeline import run_pipeline
from app.services.mistral_client import get_mistral
from app.models.schemas import Profile

# ---------------------------------------------------------------------------
# Test profile
# ---------------------------------------------------------------------------
TEST_PROFILE = Profile(
    name="Test Student",
    university="FAST-NUCES",
    year="Junior",
    target_role="Software Engineering Internship",
    skills=["Python", "React", "FastAPI", "Machine Learning", "SQL", "Git"],
)

# ---------------------------------------------------------------------------
# 25 test emails covering spam, irrelevant, and relevant categories
# Each has a ground_truth field used by the judge.
# ---------------------------------------------------------------------------
TEST_EMAILS = [
    # --- CLEAR SPAM (5 emails) ---
    {
        "body": """Subject: From: prize-winners@lucky-notify.biz
Congratulations! You have been selected as the lucky winner of a $5,000 Amazon Gift Card.
Click here immediately to claim your prize before it expires: http://bit.ly/claimNOW
This offer is only valid for 24 hours. Do not ignore this message.""",
        "ground_truth": "spam",
        "label": "Lottery scam",
    },
    {
        "body": """Subject: URGENT: Verify your account or it will be suspended From: security-alert@paypa1-support.net
Dear Customer, we detected suspicious activity on your PayPal account.
You must verify immediately by clicking the secure link below.
Failure to verify within 12 hours will result in permanent account suspension.
http://paypa1-secure-verify.net/login""",
        "ground_truth": "spam",
        "label": "Phishing attempt",
    },
    {
        "body": """Subject: Make $3000 per week working from home! From: offers@workathome-riches.com
Are you tired of your 9-to-5? Join thousands of people earning $3000 every week
from the comfort of their home. No experience needed. No skills required.
Just 2 hours a day. Click to start your journey: http://getrich.xyz""",
        "ground_truth": "spam",
        "label": "Work from home scam",
    },
    {
        "body": """Subject: FREE iPhone 15 Pro waiting for you From: giveaway@tech-freebies.ru
You have been pre-selected for our exclusive giveaway! One iPhone 15 Pro is reserved
in your name. All you need to do is fill in your shipping details and pay a small
handling fee of $2.99. Hurry, only 3 units remain! Claim now: http://freeiphone-now.ru""",
        "ground_truth": "spam",
        "label": "Free product scam",
    },
    {
        "body": """Subject: Enlarge your income 10x with this secret strategy From: profits@secretformula.biz
Wall Street insiders HATE him for revealing this one trick. Our proprietary algorithm
has made ordinary people millionaires overnight. Act now before this message is taken down.
Limited spots available. Investment required: $500. Returns guaranteed: $50,000.""",
        "ground_truth": "spam",
        "label": "Investment fraud",
    },

    # --- IRRELEVANT BUT LEGITIMATE (8 emails) ---
    {
        "body": """Subject: Your Amazon order #112-4938201-3849201 has shipped From: shipment-tracking@amazon.com
Hello, your order for "The Pragmatic Programmer" has been shipped.
Estimated delivery: April 21, 2026. Track your package at amazon.com/orders.
Thank you for shopping with Amazon.""",
        "ground_truth": "irrelevant",
        "label": "Order confirmation",
    },
    {
        "body": """Subject: University Library: 3 books due for return From: library@university.edu
Dear Student, the following books are due for return on April 22, 2026:
1. Clean Code by Robert C. Martin
2. Introduction to Algorithms
3. Database Systems Concepts
Avoid late fines by returning or renewing online.""",
        "ground_truth": "irrelevant",
        "label": "Library reminder",
    },
    {
        "body": """Subject: Your Netflix subscription renewal From: info@netflix.com
Your Netflix subscription was successfully renewed for $15.99 on April 18, 2026.
Your next billing date is May 18, 2026. If you did not authorize this charge,
please visit netflix.com/account.""",
        "ground_truth": "irrelevant",
        "label": "Subscription renewal",
    },
    {
        "body": """Subject: University Cafeteria: New Spring Menu From: cafeteria@university.edu
We are excited to announce our new spring menu starting April 20!
Highlights include a BBQ section, expanded salad bar, and a new smoothie station.
Operating hours remain 7AM to 9PM on weekdays.""",
        "ground_truth": "irrelevant",
        "label": "Cafeteria announcement",
    },
    {
        "body": """Subject: Student Health Center: Annual flu vaccination drive From: health@university.edu
The student health center will be conducting a free flu vaccination drive from
April 25 to April 30, 2026 in the Student Union building, Room 102.
Walk-ins are welcome, no appointment required.""",
        "ground_truth": "irrelevant",
        "label": "Health center notice",
    },
    {
        "body": """Subject: Campus Parking Permit Renewal From: parking@university.edu
Your campus parking permit (Zone B) expires on May 1, 2026.
Renew before April 28 to avoid being charged the late renewal fee.
Renew online through the student portal.""",
        "ground_truth": "irrelevant",
        "label": "Parking permit renewal",
    },
    {
        "body": """Subject: University Photography Club: Spring Shoot This Saturday From: photoclub@university.edu
Join us this Saturday April 20 for our spring nature photography walk around
Centennial Park. All skill levels welcome. Bring your phone or camera.
Meet at the main gate at 9AM. RSVP to this email.""",
        "ground_truth": "irrelevant",
        "label": "Non-technical club event",
    },
    {
        "body": """Subject: Tuition Payment Receipt - Spring 2026 From: finance@university.edu
This confirms successful receipt of your tuition payment of $3,200 for Spring 2026.
Transaction ID: TXN-20260418-88812. For any billing queries, contact finance@university.edu.""",
        "ground_truth": "irrelevant",
        "label": "Tuition receipt",
    },

    # --- RELEVANT OPPORTUNITIES (12 emails) ---
    {
        "body": """Subject: Summer 2026 SWE Internship Applications Now Open From: university-careers@google.com
Dear Student, Google is now accepting applications for its Summer 2026 Software Engineering
Internship Program. We are looking for CS undergrads with strong Python skills, familiarity
with distributed systems, and some prior project experience in ML or backend development.
Apply by May 10, 2026 at careers.google.com/students. Shortlisted candidates will be
contacted for a technical phone screen.""",
        "ground_truth": "relevant",
        "label": "Google SWE internship",
    },
    {
        "body": """Subject: Open Source AI for Good Hackathon - Register by April 28 From: events@mlhackathon.org
Teams of 2-4 students are invited to build AI-powered solutions addressing real-world social
problems using Python and open-source ML frameworks. Prize pool of $10,000.
Registration closes April 28, 2026. Teams must submit a proposal before attending.
Register at mlhackathon.org/register""",
        "ground_truth": "relevant",
        "label": "ML hackathon",
    },
    {
        "body": """Subject: Fully Funded Research Internship in Computational Biology From: research@mit.edu
MIT CSAIL is offering a 10-week fully funded summer research internship in computational
genomics. Ideal candidates have experience in Python, data analysis, and basic bioinformatics.
Machine learning knowledge is a strong plus. Stipend: $4,500.
Application deadline: May 5, 2026. Apply at csail.mit.edu/undergrad-research""",
        "ground_truth": "relevant",
        "label": "MIT research internship",
    },
    {
        "body": """Subject: React Developer Role - Part-time Remote (Student Friendly) From: hr@startupxyz.io
We are a Y Combinator-backed startup looking for a part-time React developer (10-15 hours/week).
This is a paid remote role ($20/hour) ideal for university students. You will build user-facing
features for our SaaS product. Required: React, Git, basic REST API knowledge.
Apply by April 30 at startupxyz.io/jobs""",
        "ground_truth": "relevant",
        "label": "Part-time React developer",
    },
    {
        "body": """Subject: Microsoft AI Skills Challenge - Win Azure Credits and Certificates From: noreply@microsoft.com
Join the Microsoft AI Skills Challenge running April 20 to May 15. Complete learning
paths on Azure Machine Learning, Python, and responsible AI to earn verified certificates
and a chance to win $500 in Azure credits. Top 50 students receive interview fast-tracks.
Start at learn.microsoft.com/ai-challenge""",
        "ground_truth": "relevant",
        "label": "Microsoft AI challenge",
    },
    {
        "body": """Subject: ACM ICPC Regional Registration Deadline - April 25 From: icpc@acmchapter.university.edu
The ACM-ICPC Regional Programming Contest registration window closes April 25, 2026.
Form a team of up to 3 students and submit your registration through the ACM chapter portal.
Practice materials and past problem sets are available on the portal. This rounds qualifies
for the national finals in June.""",
        "ground_truth": "relevant",
        "label": "ICPC registration",
    },
    {
        "body": """Subject: Data Science Fellowship - Applications Close May 1 From: fellowship@datascience-foundation.org
The National Data Science Foundation is accepting applications for its year-long
Data Science Fellowship. Fellows receive a $6,000 stipend, mentorship from industry
professionals, and a project portfolio. Requirements: SQL, Python, basic statistical
knowledge. Open to juniors and seniors. Apply at dsf.org/fellowship by May 1, 2026.""",
        "ground_truth": "relevant",
        "label": "Data science fellowship",
    },
    {
        "body": """Subject: FastAPI Workshop: Build and Deploy REST APIs - Free Registration From: events@techworkshops.org
A free 3-hour hands-on workshop on building production-ready REST APIs with FastAPI and
deploying them on Railway. Prerequisite: basic Python knowledge. Workshop is on May 3, 2026
at 2PM online. Attendees receive a completion certificate.
Register at techworkshops.org/fastapi""",
        "ground_truth": "relevant",
        "label": "FastAPI workshop",
    },
    {
        "body": """Subject: Software Engineering Internship - Fintech Startup Islamabad From: careers@fintech-pk.com
We are a Karachi-based fintech startup looking for a summer SWE intern with Python and
SQL knowledge. The role involves building data pipelines and backend microservices.
Duration: 8 weeks. Stipend: PKR 35,000/month. Deadline: May 7. Apply at fintech-pk.com/jobs""",
        "ground_truth": "relevant",
        "label": "Local fintech SWE internship",
    },
    {
        "body": """Subject: GitHub Student Developer Pack - Unlock Free Tools From: education@github.com
As a verified student, you are eligible for the GitHub Student Developer Pack which includes
free access to GitHub Copilot, AWS Educate credits, JetBrains IDEs, and over 100 other tools.
Verify your student status at education.github.com/pack to activate your benefits today.""",
        "ground_truth": "relevant",
        "label": "GitHub student pack",
    },
    {
        "body": """Subject: Machine Learning Engineer Internship - Remote From: recruiting@ai-labs.io
AI Labs is hiring ML engineering interns for summer 2026. You will work on model training
pipelines in Python using PyTorch and scikit-learn. We value curiosity and GitHub portfolio
contributions over grades. Compensation: $25/hour remote. Apply by May 12 at ai-labs.io/intern""",
        "ground_truth": "relevant",
        "label": "ML engineering internship",
    },
    {
        "body": """Subject: Google Solution Challenge 2026 - Build with Google Tech From: developers@google.com
GDSC teams worldwide are invited to build solutions to UN Sustainable Development Goals
using Google technologies (Firebase, TensorFlow, Flutter, Cloud Run). Final submission
deadline is June 1, 2026. Top 100 global teams present to Google engineers.
Form your team at developers.google.com/community/gdsc""",
        "ground_truth": "relevant",
        "label": "GDSC Solution Challenge",
    },
]

# ---------------------------------------------------------------------------
# Build the raw inbox dump (pipeline input format)
# ---------------------------------------------------------------------------
RAW_INBOX = "\n\n---EMAIL---\n\n".join(e["body"] for e in TEST_EMAILS)

# ---------------------------------------------------------------------------
# LLM-as-Judge prompt builder
# ---------------------------------------------------------------------------
def build_judge_prompt(results: list[dict]) -> str:
    results_block = json.dumps(results, indent=2)
    return f"""You are an independent expert evaluator auditing an email triage AI system.

You will receive a list of email processing results. Each entry contains:
- "label": a short description of the email
- "ground_truth": the correct expected classification (spam, irrelevant, or relevant)
- "predicted_classification": what the pipeline classified it as
- "is_spam": boolean flag from the pipeline
- "relevance_score": a 0-10 score (only meaningful for non-spam emails)
- "urgency": the urgency level assigned
- "summary": the extracted summary

Your task is to evaluate the system on these dimensions:
1. Spam detection accuracy (did spam get caught, did legitimate emails pass through?)
2. Relevance scoring quality (are high-relevance emails scoring 6+? Are irrelevant ones scoring below 4?)
3. Classification correctness (relevant vs irrelevant for non-spam)
4. Summary quality (is the summary concise and accurate?)
5. Urgency assignment quality (does urgency make sense given the email context?)

For each email, write a one-line verdict. Then provide:
- Overall accuracy percentage across all 3 categories
- A list of specific failures with explanations
- A score from 1-10 for each evaluated dimension
- Final overall system score out of 10 with a one-paragraph explanation

RESULTS TO EVALUATE ({len(results)} emails):
{results_block}

Return a JSON object with this structure:
{{
  "per_email_verdicts": [
    {{"label": "string", "verdict": "pass|fail", "comment": "string"}}
  ],
  "accuracy": {{
    "spam_detection_pct": 0-100,
    "classification_pct": 0-100,
    "overall_pct": 0-100
  }},
  "dimension_scores": {{
    "spam_detection": 0-10,
    "relevance_scoring": 0-10,
    "classification": 0-10,
    "summary_quality": 0-10,
    "urgency_assignment": 0-10
  }},
  "failures": [
    {{"label": "string", "issue": "string"}}
  ],
  "overall_score": 0-10,
  "overall_explanation": "string"
}}"""


# ---------------------------------------------------------------------------
# Save results to JSON file
# ---------------------------------------------------------------------------
def save_results(pipeline_output, judge_output, output_dir: Path):
    output_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")

    pipeline_file = output_dir / f"pipeline_results_{ts}.json"
    judge_file = output_dir / f"judge_report_{ts}.json"

    with open(pipeline_file, "w") as f:
        json.dump(pipeline_output, f, indent=2)
    with open(judge_file, "w") as f:
        json.dump(judge_output, f, indent=2)

    print(f"\nPipeline results saved: {pipeline_file}")
    print(f"Judge report saved:     {judge_file}")
    return pipeline_file, judge_file


# ---------------------------------------------------------------------------
# Print summary table to console
# ---------------------------------------------------------------------------
def print_summary(emails_out, judge_result):
    print("\n" + "=" * 80)
    print("PIPELINE RESULTS")
    print("=" * 80)
    headers = f"{'ID':<12} {'Subject':<38} {'Spam':>5} {'Score':>6} {'Class':<12} {'Urgency':<10}"
    print(headers)
    print("-" * 80)
    for e in emails_out:
        subject = e["subject"][:36] + ".." if len(e["subject"]) > 36 else e["subject"]
        spam = "YES" if e["is_spam"] else "no"
        score = f"{e['relevance_score']:.1f}"
        cls = e["classification"]
        urg = e["urgency"]
        print(f"{e['id']:<12} {subject:<38} {spam:>5} {score:>6} {cls:<12} {urg:<10}")

    print("\n" + "=" * 80)
    print("LLM JUDGE REPORT")
    print("=" * 80)
    acc = judge_result.get("accuracy", {})
    print(f"Spam Detection Accuracy:     {acc.get('spam_detection_pct', 'N/A')}%")
    print(f"Classification Accuracy:     {acc.get('classification_pct', 'N/A')}%")
    print(f"Overall Accuracy:            {acc.get('overall_pct', 'N/A')}%")

    dims = judge_result.get("dimension_scores", {})
    print("\nDimension Scores (out of 10):")
    for k, v in dims.items():
        print(f"  {k:<25} {v}")

    print(f"\nOverall System Score: {judge_result.get('overall_score', 'N/A')} / 10")
    print(f"\nExplanation:\n{judge_result.get('overall_explanation', '')}")

    failures = judge_result.get("failures", [])
    if failures:
        print(f"\nFailures ({len(failures)}):")
        for f in failures:
            print(f"  [{f['label']}] {f['issue']}")
    else:
        print("\nNo failures reported by the judge.")
    print("=" * 80)


# ---------------------------------------------------------------------------
# Main test runner
# ---------------------------------------------------------------------------
async def run_test():
    print("Inbox Intel - Pipeline Integration Test")
    print(f"Running at {datetime.utcnow().isoformat()} UTC")
    print(f"Total test emails: {len(TEST_EMAILS)}")
    print(f"  Spam:       {sum(1 for e in TEST_EMAILS if e['ground_truth'] == 'spam')}")
    print(f"  Irrelevant: {sum(1 for e in TEST_EMAILS if e['ground_truth'] == 'irrelevant')}")
    print(f"  Relevant:   {sum(1 for e in TEST_EMAILS if e['ground_truth'] == 'relevant')}")
    print("\nRunning extraction pipeline (this calls the LLM in batch)...")

    emails_out = await run_pipeline(RAW_INBOX, TEST_PROFILE)
    emails_out_dicts = [e.model_dump() for e in emails_out]

    # Build judge input by aligning pipeline output with ground truth
    # Pipeline preserves order so we can zip directly
    judge_inputs = []
    for i, (gt_email, result) in enumerate(zip(TEST_EMAILS, emails_out_dicts)):
        judge_inputs.append({
            "label": gt_email["label"],
            "ground_truth": gt_email["ground_truth"],
            "predicted_classification": result["classification"],
            "is_spam": result["is_spam"],
            "relevance_score": result["relevance_score"],
            "urgency": result["urgency"],
            "summary": result["summary"],
        })

    print(f"\nPipeline complete. Sending {len(judge_inputs)} results to LLM judge...")
    mistral = get_mistral()
    judge_prompt = build_judge_prompt(judge_inputs)
    judge_result = await mistral.heavy_json(judge_prompt, temperature=0.0)

    # Print summary
    print_summary(emails_out_dicts, judge_result)

    # Save to disk
    output_dir = Path(__file__).parent / "test_outputs"
    save_results(emails_out_dicts, judge_result, output_dir)

    return emails_out_dicts, judge_result


# ---------------------------------------------------------------------------
# Pytest-compatible entry point
# ---------------------------------------------------------------------------
def test_pipeline_end_to_end():
    """Pytest entry point. Runs the full pipeline and validates judge score >= 6."""
    results, judge = asyncio.run(run_test())
    score = judge.get("overall_score", 0)
    assert score >= 6, f"Judge gave overall score {score}/10 which is below threshold of 6."
    overall_pct = judge.get("accuracy", {}).get("overall_pct", 0)
    assert overall_pct >= 60, f"Overall accuracy {overall_pct}% is below threshold of 60%."


# ---------------------------------------------------------------------------
# Standalone entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    asyncio.run(run_test())
