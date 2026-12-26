# Code with tricky rules

1. Read the callers, tests and nearby code first. In an empty folder, name the public standard or real tool whose behaviour the request implies.
2. List the rules before writing: ordering, boundaries, precedence, what is invalid, what is impossible, and what the request leaves open. For open points choose the behaviour of the real tool and mention it in the report.
3. Validate the raw input strictly. `int()` accepts `+1`, `1_0`, spaces and non-ASCII digits; similar conversions hide bad input.
4. Implement the rule directly, so that the code reads like the rule.
5. Recall the public specification section by section and write its examples down as tests, including the odd ones, before trusting your own idea of the rule. Count how many sections have none.
6. Check it against something independent: the real tool if allowed, or a slow brute-force version written from the rules without reusing your parser. Compare on thousands of random inputs from a small alphabet, so collisions and precedence cases occur often.
7. Add boundary cases by hand: empty, first/last, exactly equal, leap/rollover, impossible input that could loop forever, very large input.
8. When a mismatch appears, find out which side is wrong from the rule itself. Do not adjust the checker until it agrees.
9. Rerun everything after the last edit, cleanups included.
