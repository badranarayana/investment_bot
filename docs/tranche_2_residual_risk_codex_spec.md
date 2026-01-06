# 📄 Tranche-2 Residual Risk Preservation — Codex Spec

## Objective
When adding **Tranche-2**, the system **must keep total downside risk unchanged** from Tranche-1.

---

## Definitions

```text
E1 = Entry price of Tranche-1
Q1 = Quantity of Tranche-1
S1 = Stop-loss after Tranche-1

E2 = Entry price of Tranche-2
Q2 = Quantity of Tranche-2
S2 = New stop-loss after adding Tranche-2
```

### Initial Risk
```text
Initial_Risk = (E1 - S1) × Q1
```

---

## Risk Invariant (Mandatory)

```text
Total_Risk_After_Tranche_2 == Initial_Risk
```

Expanded form:

```text
(E1 - S2) × Q1 + (E2 - S2) × Q2 = Initial_Risk
```

If this invariant is violated:
❌ Tranche-2 must NOT be added

---

## Stop-Loss Calculation (Preferred Method)

Use this when **Tranche-2 quantity is pre-decided**.

```text
S2 =
(
  (E1 × Q1 + E2 × Q2) - Initial_Risk
)
/
(Q1 + Q2)
```

### Validation Rules
```text
S2 > S1
S2 < E2
```

If either rule fails:
❌ Do NOT add Tranche-2

---

## Quantity Calculation (Alternative Method)

Use this when **stop-loss is fixed** (ATR / PSAR driven).

```text
Q2 =
(
  Initial_Risk - (E1 - S2) × Q1
)
/
(E2 - S2)
```

### Validation Rule
```text
Q2 > 0
```

If `Q2 ≤ 0`:
❌ Do NOT add Tranche-2

---

## Worked Example

```text
E1 = 100
S1 = 90
Q1 = 40

Initial_Risk = (100 - 90) × 40 = 400

E2 = 110
Q2 = 25
```

Calculate new stop:

```text
S2 =
((100×40 + 110×25) - 400) / (40 + 25)
≈ 97.7
```

Validation:
```text
97.7 > 90  ✅
97.7 < 110 ✅
```

✔ Tranche-2 allowed  
✔ Residual risk preserved

---

## Codex Summary

> When adding Tranche-2, **risk must be mathematically frozen**.  
> Profit from Tranche-1 funds the new exposure.  
> If risk cannot be preserved, the tranche is rejected.

---

## Hard Rule

```text
Risk is paid once. Exposure is earned.
```
