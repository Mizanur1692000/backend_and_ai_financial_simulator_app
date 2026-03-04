def calculate_financial_impact(data: dict):
    """Perform calculations using whatever fields are present.

    All values are retrieved with ``dict.get`` and default to zero (or an
    empty string for categorical data) so that missing keys do not raise
    ``KeyError``.  Division operations are guarded against zero inputs.  If
    nothing useful is provided, the returned dict will still contain the
    expected keys but many of them will be zero or ``None``.
    """

    monthly_income = data.get("monthlyIncome") or 0
    rent = data.get("rent") or 0
    utilities = data.get("utilities") or 0
    subscriptions = data.get("subscriptionsInsurance") or 0
    existing_loans = data.get("existingLoans") or 0
    variable_expenses = data.get("variableExpenses") or 0
    current_savings = data.get("currentSavings") or 0
    purchase_amount = data.get("purchaseAmount") or 0
    dependents = data.get("dependents") or 0

    payment_type = data.get("paymentType") or "full"
    interest_rate = data.get("interestRate") or 0
    loan_duration = data.get("loanDuration") or 0

    income_stability = data.get("incomeStability") or ""
    risk_tolerance = data.get("riskTolerance") or ""

    fixed_expenses = rent + utilities + subscriptions
    baseline_expenses = fixed_expenses + existing_loans + variable_expenses

    disposable_income = monthly_income - baseline_expenses

    monthly_payment = 0
    total_payable = purchase_amount

    if payment_type == "loan" and loan_duration > 0:
        total_payable = purchase_amount + (
            purchase_amount * (interest_rate / 100) * (loan_duration / 12)
        )
        monthly_payment = total_payable / loan_duration

    new_disposable_income = disposable_income - monthly_payment

    savings_after_purchase = current_savings
    if payment_type == "full":
        savings_after_purchase -= purchase_amount

    emergency_months = 3 + (dependents * 0.5)
    emergency_buffer = baseline_expenses * emergency_months

    if monthly_income > 0:
        income_ratio = new_disposable_income / monthly_income
    else:
        income_ratio = 0

    risk_multiplier = 1.0

    if income_stability == "unpredictable":
        risk_multiplier -= 0.20
    elif income_stability == "sometimes_changes":
        risk_multiplier -= 0.10
    elif income_stability == "very_stable":
        risk_multiplier += 0.05

    if risk_tolerance == "safety":
        risk_multiplier -= 0.10
    elif risk_tolerance == "risk_ok":
        risk_multiplier += 0.10

    adjusted_ratio = income_ratio * risk_multiplier

    if monthly_income <= 0:
        risk_level = "UNKNOWN"
    elif adjusted_ratio > 0.30 and savings_after_purchase > emergency_buffer:
        risk_level = "SAFE"
    elif adjusted_ratio > 0.10:
        risk_level = "TIGHT"
    else:
        risk_level = "RISKY"

    recovery_months = None
    if payment_type == "full" and new_disposable_income > 0:
        recovery_months = purchase_amount / new_disposable_income

    return {
        "fixed_expenses": round(fixed_expenses, 2),
        "baseline_expenses": round(baseline_expenses, 2),
        "baseline_disposable_income": round(disposable_income, 2),
        "monthly_payment": round(monthly_payment, 2),
        "total_payable": round(total_payable, 2),
        "new_disposable_income": round(new_disposable_income, 2),
        "savings_after_purchase": round(savings_after_purchase, 2),
        "emergency_buffer": round(emergency_buffer, 2),
        "income_ratio": round(income_ratio, 4),
        "adjusted_ratio": round(adjusted_ratio, 4),
        "risk_level": risk_level,
        "recovery_months": round(recovery_months, 2) if recovery_months is not None else None,
    }
