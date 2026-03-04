from django.conf import settings

import json
import re


def _assessment_title_from_risk_level(risk_level: str) -> str:
    risk_level = (risk_level or "").upper()
    if risk_level == "SAFE":
        return "You're in Good Shape!"
    if risk_level == "TIGHT":
        return "Proceed with Caution"
    if risk_level == "UNKNOWN":
        return "Insufficient Data"
    return "High Financial Risk"


def _build_goal_plan_section(user_data: dict) -> str:
    plan_name = user_data.get("planName")
    target_amount = user_data.get("targetAmount")
    target_date = user_data.get("targetDate")
    short_description = user_data.get("goalDescription")

    has_any = any(
        v not in (None, "")
        for v in (plan_name, target_amount, target_date, short_description)
    )
    if not has_any:
        return ""

    lines = ["Future Goal Plan (optional):"]
    if plan_name not in (None, ""):
        lines.append(f"- Plan Name: {plan_name}")
    if target_amount is not None:
        lines.append(f"- Target Amount: {target_amount}")
    if target_date is not None:
        lines.append(f"- Target Date: {target_date}")
    if short_description not in (None, ""):
        lines.append(f"- Short Description: {short_description}")

    return "\n".join(lines) + "\n"


def _build_user_profile_section(user_profile: dict) -> str:
    if not user_profile:
        return ""

    lines = ["═══ Authenticated User Profile ═══"]
    if user_profile.get("username"):
        lines.append(f"Username: {user_profile['username']}")
    if user_profile.get("email"):
        lines.append(f"Email: {user_profile['email']}")
    if user_profile.get("date_joined"):
        lines.append(f"Member Since: {user_profile['date_joined']}")

    return "\n".join(lines) + "\n"


def _extract_json_object(text: str) -> dict | None:
    if not text:
        return None
    match = re.search(r"\{[\s\S]*\}", text)
    if not match:
        return None

    candidate = match.group(0).strip()
    try:
        return json.loads(candidate)
    except Exception:
        return None


def generate_ai_guidance(user_data: dict, calculation: dict, user_profile: dict | None = None):

    try:
        from langchain_google_genai import ChatGoogleGenerativeAI
    except ImportError:
        return {
            "assessment_title": _assessment_title_from_risk_level(
                calculation.get("risk_level")
            ),
            "risk_level": calculation.get("risk_level"),
            "guidance": "",
            "key_insights": [],
            "safer_alternatives": [],
        }

    try:
        llm = ChatGoogleGenerativeAI(
            model="gemini-2.5-flash",
            google_api_key=settings.GEMINI_API_KEY,
            temperature=0.3,
        )
    except Exception:
        return {
            "assessment_title": _assessment_title_from_risk_level(
                calculation.get("risk_level")
            ),
            "risk_level": calculation.get("risk_level"),
            "guidance": "",
            "key_insights": [],
            "safer_alternatives": [],
        }

    goal_plan_section = _build_goal_plan_section(user_data)
    user_profile_section = _build_user_profile_section(user_profile or {})

    try:
        from langchain_core.prompts import ChatPromptTemplate
    except ImportError:
        return {
            "assessment_title": _assessment_title_from_risk_level(
                calculation.get("risk_level")
            ),
            "risk_level": calculation.get("risk_level"),
            "guidance": "",
            "key_insights": [],
            "safer_alternatives": [],
        }

    prompt = ChatPromptTemplate.from_template("""
You are a conservative financial advisor.  Analyze ONLY the data marked as
provided below.  Values shown as "N/A" mean the user did not supply that
information — do NOT guess or assume those values.

Return ONLY valid JSON (no markdown, no extra text) with this schema:
{{
    "guidance": string,
    "key_insights": [
        {{"title": string, "detail": string}}
    ],
    "safer_alternatives": [string]
}}

Rules:
- Keep guidance concise and practical (1-2 short paragraphs).
- key_insights: 2-4 items, each with a short title + 1 sentence detail.
- safer_alternatives: 3-6 items as short actionable bullets.
- If risk is SAFE, alternatives can be "optional optimizations".
- If risk is UNKNOWN, explain that more data is needed and provide general tips.
- If a Future Goal Plan is provided, incorporate it (impact on goal timeline and adjustments).
- Base your analysis ONLY on the fields that have actual values.
- If user profile information is available, personalize the advice accordingly.

{user_profile_section}

═══ User Profile ═══
Monthly Income: {monthlyIncome}
Dependents: {dependents}
Household Responsibility: {householdResponsibilityLevel}
Income Stability: {incomeStability}
Risk Tolerance: {riskTolerance}

═══ Current Finances ═══
Rent / Mortgage: {rent}
Utilities / Internet: {utilities}
Subscriptions / Insurance: {subscriptionsInsurance}
Existing Loan Payments: {existingLoans}
Variable Expenses: {variableExpenses}
Current Savings: {currentSavings}

═══ Proposed Purchase ═══
Purchase Amount: {purchaseAmount}
Payment Type: {paymentType}
Loan Duration (months): {loanDuration}
Interest Rate (annual %): {interestRate}

{goal_plan_section}

═══ Calculated Financial Results ═══
Fixed Expenses: {fixed_expenses}
Total Baseline Expenses: {baseline_expenses}
Baseline Disposable Income: {baseline_disposable_income}
Total Payable (with interest): {total_payable}
Monthly Payment: {monthly_payment}
Disposable Income After Purchase: {new_disposable_income}
Savings After Purchase: {savings_after_purchase}
Emergency Buffer Needed: {emergency_buffer}
Income Ratio (disposable/income): {income_ratio}
Risk-Adjusted Ratio: {adjusted_ratio}
Risk Level: {risk_level}
Recovery Months (full payment only): {recovery_months}
""")

    chain = prompt | llm

    context: dict = {**user_data, **calculation}
    prompt_keys = [
        "monthlyIncome", "dependents", "householdResponsibilityLevel",
        "incomeStability", "riskTolerance",
        "rent", "utilities", "subscriptionsInsurance", "existingLoans",
        "variableExpenses", "currentSavings",
        "purchaseAmount", "paymentType", "loanDuration", "interestRate",
        "fixed_expenses", "baseline_expenses", "baseline_disposable_income",
        "total_payable", "monthly_payment", "new_disposable_income",
        "savings_after_purchase", "emergency_buffer", "income_ratio",
        "adjusted_ratio", "risk_level", "recovery_months",
    ]
    safe_context = {k: context.get(k, "N/A") for k in prompt_keys}
    safe_context = {k: ("N/A" if v is None else v) for k, v in safe_context.items()}
    safe_context["goal_plan_section"] = goal_plan_section
    safe_context["user_profile_section"] = user_profile_section

    response = chain.invoke(safe_context)
    raw_text = getattr(response, "content", "")

    parsed = _extract_json_object(raw_text)
    if not isinstance(parsed, dict):
        parsed = {}

    guidance = parsed.get("guidance") if isinstance(parsed.get("guidance"), str) else raw_text

    key_insights = parsed.get("key_insights")
    if not isinstance(key_insights, list):
        key_insights = []
    normalized_insights: list[dict] = []
    for item in key_insights:
        if not isinstance(item, dict):
            continue
        title = item.get("title")
        detail = item.get("detail")
        if isinstance(title, str) and isinstance(detail, str) and title.strip() and detail.strip():
            normalized_insights.append({"title": title.strip(), "detail": detail.strip()})

    safer_alternatives = parsed.get("safer_alternatives")
    if not isinstance(safer_alternatives, list):
        safer_alternatives = []
    normalized_alternatives: list[str] = []
    for alt in safer_alternatives:
        if isinstance(alt, str) and alt.strip():
            normalized_alternatives.append(alt.strip())

    risk_level = calculation.get("risk_level")
    return {
        "assessment_title": _assessment_title_from_risk_level(risk_level),
        "risk_level": risk_level,
        "guidance": guidance.strip() if isinstance(guidance, str) else "",
        "key_insights": normalized_insights,
        "safer_alternatives": normalized_alternatives,
    }
