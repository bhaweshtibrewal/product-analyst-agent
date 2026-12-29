# Reading results honestly

## Rules

- **Small numbers:** below about 30 accounts in a group, report counts, not percentages. Never run significance tests
  on a handful.
- **Before and after a dated change is a comparison, not a cause.** Write "after the change, X moved from a to b".
  Never write "the change caused".
- **State exclusions and the period** every time. Say when test data is all there is.
- **Recommendations** carry the evidence (source and date), the confidence and what would change it. If the evidence
  is thin, say so.
- **A founder's passing remark is a hypothesis to test,** not a finding.

## Read format

```
Question: <the decision this feeds>
Query: <path to .sql>   Output: <path to .out.txt, run time>
Period: <dates, time zone>   Excluded: <list and count>
Result: <numbers, counts for small groups>
Caveats: <blind spots, data quality, what else changed in the window>
Recommendation: <Recommended: (a) or (b), evidence, confidence, what would change it>
```

## Production reads

1. Save the query as a read-only file: select only, ids and counts, no names or addresses.
2. Bring it to the owner. They run it, or give an explicit go for exactly that file.
3. Save the output beside the query with the date and time.
4. Log the read in the task notes.
