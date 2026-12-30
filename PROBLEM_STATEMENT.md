# Problem statement

**CodeBuild 2.0, Open Innovation**

## Hold the stolen money, not the shopkeeper's account

When someone reports a UPI or bank fraud, the money may already have been split across many accounts in different banks. **How can bank and cyber cell officers decide, within minutes, which account to act on next and exactly how much to hold there, so that more stolen money is secured and no innocent person loses access to their own?**

## Why it matters

From 2021 to 2025, Indians reported more than 65.89 lakh financial frauds worth over ₹55,050 crore. About ₹8,189 crore was marked on hold [1]. That is roughly ₹15 of every ₹100 reported.

The response can also hurt people who did nothing wrong. A tea stall is paid ₹2,000 by a stranger, that ₹2,000 turns out to be stolen, and the whole account is frozen. In August 2026 the Allahabad High Court ruled on a case where ₹36,000 was disputed but the full account was blocked. It ordered the bank to hold only the ₹36,000 [2]. A Home Ministry procedure issued in January 2026 also prefers holding the disputed amount [3].

The rule is now clear. Working out the right amount, in the right account, before the money moves again is still hard.

## Who has this problem

1. The officer who has a list of accounts and time to act on only one at a time.
2. The victim, whose chance of recovery falls with each transfer.
3. The shopkeeper, driver or student who was paid with stolen money without knowing.

## What exists today

RBI's MuleHunter.AI flags accounts that look like mule accounts, and was live in 31 banks by December 2026 [4]. The 1930 system takes the complaint and alerts banks. FirstHop works on the step between: for this complaint, right now, **which account next, and how many rupees?**

## Our solution

1. **Trace.** Follow the reported payment through each transfer. If an account mixes stolen and clean money, the stolen share travels in proportion.
2. **Rank.** A small, explainable model estimates how likely the money is to leave within ten minutes. Accounts are ordered by money at risk.
3. **Hold.** An officer approves a hold on the disputed part only. The rest of the balance stays usable.

One rule is built in and tested: **the holds for a complaint can never add up to more than the amount stolen.**

## Evidence so far

We simulated 1,000 new cases, with an operator needing five minutes per hold:

| | Freeze whole accounts in order | FirstHop |
|---|---|---|
| Stolen money secured | 86.8% | 91.9% |
| Innocent accounts locked, per case | 1.76 | 0 |

These figures come from our own simulator with invented data. They compare methods. They do not predict real recovery rates.

## What we would build in 24 hours

| Hours | Work |
|---|---|
| 0 to 6 | Live transfer feed into YugabyteDB, with the officer's case screen |
| 6 to 12 | Holds approved by two officers at once, across two database nodes |
| 12 to 18 | Tamil and Hindi notice telling an account holder what is held and why |
| 18 to 24 | Judges play the officer against FirstHop, then pitch practice |

## Sources

1. Ministry of Home Affairs, Lok Sabha Unstarred Question 251, 21 July 2026: https://www.mha.gov.in/MHA1/Par2017/pdfs/par2026-pdfs/LS21072026/251.pdf
2. Ritesh Yadav v. Reserve Bank of India, reported by LiveLaw, 14 August 2026: https://www.livelaw.in/high-court/allahabad-high-court/cyber-fraud-allahabad-hc-bank-lien-disputed-amount-mha-sop-545790
3. Niyam, on the procedure of 2 January 2026: https://niyam.ai/blog/bank-account-frozen-cyber-fraud-lien
4. Elets CIO, 29 December 2026: https://cio.eletsonline.com/artificial-intelligence/rbi-mulehunter-ai-fraud-detection/77509/
