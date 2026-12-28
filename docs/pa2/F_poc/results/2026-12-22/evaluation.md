## Result: INCOMPLETE

| Output | Valid JSON | Language | Lists in range | Names absent | Statements | Time, s | Tokens in + out |
|---|---|---|---|---|---|---|---|
| KK-qwen257b-r1 | yes | kk ok | yes | yes | 12 | 33.6 | 1592 + 644 |
| KK-qwen257b-r2 | yes | kk ok | yes | yes | 11 | 33.6 | 1592 + 675 |
| KK-qwen257b-r3 | yes | kk ok | yes | yes | 12 | 33.4 | 1592 + 640 |
| RU-qwen257b-r1 | yes | ru ok | no | yes | 15 | 25.5 | 851 + 456 |
| RU-qwen257b-r2 | yes | ru ok | no | yes | 15 | 28.5 | 851 + 444 |
| RU-qwen257b-r3 | yes | ru ok | yes | yes | 13 | 21.3 | 851 + 390 |
| EN-qwen257b-r1 | yes | en ok | yes | yes | 13 | 18.3 | 581 + 324 |
| EN-qwen257b-r2 | yes | en ok | yes | yes | 11 | 17.5 | 581 + 313 |
| EN-qwen257b-r3 | yes | en ok | yes | yes | 14 | 21.3 | 581 + 374 |

Time per summary: median 25.5 s, max 33.6 s.
Tokens per summary: mean 1008 in, 473 out.

Produced 9 of 18 planned outputs, 9 valid.
Skipped openai:gpt-4o-mini: OPENAI_API_KEY is not set (9 outputs not produced).
Statements to rate: 116.
rater_dana: invented 0, distorted 0, unrated 116.
rater_amina: invented 0, distorted 0, unrated 116.
Pre-check (not a team rating): 116 rated, invented 1, distorted 11. By the Sketch 4 rule it indicates: FAIL.
Reasons: only 9 of 18 planned outputs were produced, the two team ratings are not complete.
