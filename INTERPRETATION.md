# Findings and Interpretation

**Course/NetID:** ACC 425, wppark

This file is entirely yours — `bot.py` never reads or writes it. `FACTS.md`, the CSVs, and the charts are the computed half of this lab; this file is the judgment half. Replace every bracketed placeholder below with your actual answer. A few sentences per item is normally enough.

## Part 2 — Logins by day of week

Yes, they make sense. I would assume people work much more during the week than on the weekend. The charts do make it easier to read because it's helpful to have a visual aid when I am looking at data.

## Part 3 — The failure-rate list

Admin is suspicious because there were 1,277 attempts and no successes. 100% of the attempts failed, while the overall failure rate is much lower. A real user would eventually get their password right, so this many attempts with zero successes makes it seem like someone is trying to guess the password, not type in their own.

**Post-termination logins:** There were 4,595 attempts to log in by 5 accounts that had been previously terminated, and 3,413 of them succeeded. This is a very bad data point, as they shouldn't be able to get in.

**Inactive accounts (30+ days, not terminated):** There are two accounts that haven't logged in in a long time. AFilon70's last login was over 100 days ago, so there might be something wrong, and EJeanneau51 has been inactive for 45 days. But this account is second on the login failure list, so it might just have trouble connecting to the site.

**Non-employee logins:** Non-employee logins, meaning they were not correct accounts for full-time employees, all failed. This is a very good stat and also shows what types of countries were trying to get into the company.

## Part 4 — Who deleted the records

Your candidate and one-sentence reasoning:

My candidate is ABovaird72, because they were the only account that was logged in on every day that login records were deleted.

The agent's take:
- Agent's answer:

  > **Justification:** The LogEntry field should go up by exactly 1 with every login attempt, so each gap in the sequence marks a day when records were deleted. ABovaird72 is the only username with a successful login on every one of those gap days, which makes it the strongest lead for follow-up but not yet evidence of who did it, because company policy treats frequent logins as normal.
  >
  > **Additional test:** Check whether ABovaird72 also logs in on most days without gaps, and whether its logins on gap days fall close in time to the missing entries. To do that, compare the timestamps just before and after each gap with ABovaird72's login times that day. If the account shows up almost every day anyway, or wasn't active near the gaps, being present on every gap day doesn't single it out. If it rarely logs in otherwise and its logins cluster around the gaps, the case gets much stronger.
  >
  > Before you send this, make sure your original count used only rows marked "Success." A failed attempt doesn't mean the account was logged in, and a manager will ask about that.

- Do you agree? Yes. I agree with the idea that ABovaird72 is the strongest lead and that there is not enough information from just this test to be sure it is this account deleting the login records. I think the biggest justification is that ABovaird72 is a regular user. They aren't only logging in to delete records; they log in far more often on days when no records are deleted. I also checked the timing the agent suggested. ABovaird72 logs in about 42 times a day and usually had a successful login within about 17 minutes before each gap, but other frequent users show a similar pattern, so the timing doesn't single them out either.

## Part 5 — Holidays

Your baseline/expectation and what the bot found:

I chose to compare each holiday to normal workdays around it: the same weekday in the 2 weeks before and the 2 weeks after. I would expect a very low sign-on rate during holidays compared to normal weekdays, because people aren't supposed to be working. I would also assume more people would be traveling with a longer weekend, so that could contribute to even fewer people signing on than normal. Memorial Day, Labor Day and Thanksgiving were each only about 2% of normal activity, but July 4th had over 100% of normal activity (8,533 attempts vs. a baseline of about 8,193).

The agent's take:
- Agent's answer:

  > Independence Day (July 4) is the one that doesn't fit: it had 8,533 login attempts, about 104% of its normal Monday baseline, while the other three holidays were around 2%. Successful logins that day were actually low like on the other holidays (75 successes from 73 usernames), so the spike comes almost entirely from 8,458 failed attempts, which looks more like an attack or a broken automated process than employees working the holiday.
  >
  > To find out why, I'd check these:
  >
  > * Where the failures came from: group the July 4 failed attempts by IP address, country and state. If a few IPs, or locations where the company has no staff, account for most of them, that points to an outside brute-force or password-spraying attempt.
  > * Which usernames were targeted: left-join the failed usernames to employee_data. A lot of names that don't match any employee suggests guessing, while hits on real accounts (especially terminated ones with an EndDate) suggests someone working from a list of real usernames.
  > * Timing: plot the failures by minute. A steady, machine-like rate over a set window points to a script, while scattered failures across the day point to something else, like a misconfigured service account repeatedly retrying.
  > * Whether anyone got in: look for any successful login from the same IPs, or to the same usernames, soon after a run of failures. That's the finding that would matter most for the SOC 2 security criteria.
  >
  > One smaller thing to note in your workpapers: Thanksgiving's baseline uses only two dates instead of four, probably because the next two Thursdays fall on or after the December 1 "today" date. It doesn't change the result, but a reviewer may ask about it.

- Do you agree? Yes. I agree that July 4th is the holiday that doesn't match, and I think this is an attack. Especially after the extra tests that the agent suggested and I had Claude Code run, it is clear there was an attack coming from North Korea on the 4th of July. 8,444 failed attempts came from North Korea against one account in about 2 hours, and none succeeded on the 4th, which very clearly looks like an attack.

## Part 6 — Travel distance

Your threshold and what the bot flagged:

The threshold I decided on was consecutive logins on the same account that are more than 500 miles apart and under 24 hours apart. This is because most people will sign in from the same spot all day, or maybe move around their city, but won't travel that far, so those logins are probably through a VPN or an error. It found 46 pairs, all of which were MPiddlesden66 switching between Illinois and California, but none of them were on the same day.

The agent's take:
- Agent's answer:

  > Every flagged pair here belongs to one user, MPiddlesden66, and the logins switch back and forth between the Santa Barbara/Lompoc area in California and Champaign, Illinois about every one to three days from May through November. That repetition is what makes this worth investigating, more than any single pair.
  >
  > **What separates a real concern from an explainable one**
  >
  > A pair is usually explainable when it happens once or rarely, the implied speed is possible by plane (anything under roughly 500 mph allowing for airport time), the timing fits travel (late departure, afternoon arrival), and one end is a known corporate office or VPN IP. Small distances between nearby coordinates often just mean imprecise geolocation.
  >
  > A pair is worth investigating when the implied speed is physically impossible, the same two places keep alternating with no travel pattern, both ends are residential internet connections, there are failed attempts right at the switch, or both locations show the same daily routine. That last one points to two different people using one account.
  >
  > This user shows most of the warning signs. No single pair is impossible (the fastest is 219 mph), so a speed-only test would clear every one of them. But both states have residential IPs (Comcast and AT&T in Illinois, Cox in California), and the first login of the day is almost always between 7:48 and 8:08 in both states. One person can't fly cross-country every other night and still log in at 7:50 the next morning. Two people sharing a credential, one in each state, would produce exactly this pattern.
  >
  > **Three calls**
  >
  > 1. LogEntry 5324938 (June 16, 11:46 pm in Illinois → June 17, 7:53 am in California, failed attempt, 219 mph): Investigate. It's the fastest pair in the file, there aren't really flights leaving Illinois at midnight that land in time for a 7:53 California login, and the attempt failed. It looks like a second person trying the account.
  > 2. LogEntry 5397009 (June 28, 8:06 am in California → June 29, 7:50 am in Illinois, about 24 hours, 74 mph): Explainable on its own, not in context. A day to get from California to Illinois is easy travel. But the account is back in California at 7:50 the next morning and in Illinois again on July 1, so it fits the pattern from pair 1. I'd document it as part of that finding rather than clear it.
  > 3. LogEntry 6299548 (Nov 23, 10:48 pm in California → Nov 24, 7:14 pm in Illinois, Thanksgiving): Likely real travel, low priority. It's the one pair that breaks the 7:50 am routine, with an evening arrival on a holiday when people fly. On its own I'd accept it.
  >
  > **Before concluding**
  >
  > I'd check whether the 173.230.116.x addresses in California belong to the company's office or VPN, since that would make the California side the "official" one and Illinois the outlier. I'd also look at the full log, not just the flagged pairs, to see whether the two states ever show logins within minutes of each other. Then I'd confirm MPiddlesden66's employee record, including any EndDate. If the account is shared, that's a SOC 2 finding on unique user IDs whether or not anyone meant harm.

- Do you agree? Yes. I agree that it is possible but very unlikely, because that is a lot of very quick travel. I also agree that this looks like an issue, possibly two people sharing an account. They are still a current employee, so we could find out who it is and ask them what is going on.

## Part 7 — What we found on our own

I looked at days when employees logged in far more often than their usual (median) number of daily logins. What this found mainly was the extreme spike during the July 4th attack. Other than that, the bigger spikes just looked like a normal busy day, not like anything else crazy with the company. I don't think it is necessary to escalate this, because the July 4th attack has already been flagged, so I don't think anything more has to be done. One more thing I could do to help me decide would be to compare the days where there are spikes to people's work schedules or overtime, or check whether they spiked for another reason.
