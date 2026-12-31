# Tight Addition-Count and Depth Lower Bounds for the Fixed Output Map W

## Claim

Fix the output matrix $W \in \{-1, 0, 1\}^{58 \times 15}$ of the 58-term integer decomposition in `witnesses/slp_208_depth5.brent`. Treat the 58 bilinear products as independent inputs. In the signed binary straight-line program (SLP) model, each gate computes $\pm x \pm y$ at cost 1; copying, negation, and permutation cost 0.

1. Any signed binary SLP computing this 15-output linear map uses at least **95** additions.
2. Any signed binary SLP computing this map with exactly **95** additions has output-layer depth at least **5**.

The program `witnesses/slp_208_depth5.json` achieves both bounds simultaneously. These bounds apply only to the fixed linear map $W$. They do not bound the total addition count of the full matrix-multiplication program across all three layers, and they do not rule out depth 4 if 96 or more additions are allocated to the output layer.

The combinatorial reduction appears below. Three independent programs (`verifiers/incidence.cpp`, `verifiers/radix.cpp`, and `verifiers/cuts.py`) verify the finite vector relations. No Lean formalization is provided in this release.

Terms, outputs, and coordinates are 1-indexed. Let $w_i \in \{-1, 0, 1\}^{15}$ denote the output vector of product $i$, with $v$ and $-v$ treated as the same projective direction.

## 1. Transposition Leaves Few Extra Gates

Remove dead gates and let a valid output SLP have $N$ binary gates. Propagate 15 formal output variables backward through the circuit. Each gate sends its received sum with signs to its two operands. This yields $2N + 15$ contribution edges routed to $N + 58$ nonempty summation points (all 58 products appear in $W$). Merging contributions at each point takes one fewer gate than its in-degree, so the transposed program uses $N - 43$ binary gates. Retain all edges without simplifying cancellations; every path in the original circuit reverses into a path in the transpose, and conversely.

The transpose receives the 15 standard basis vectors and produces all $w_i$. Removing the 12 unit vectors leaves 46 distinct non-unit directions. Assign one gate in the transposed circuit as the representative for each of the 46 directions. Call the remaining $(N - 43) - 46 = N - 89$ gates **extra gates**, even if one happens to compute the same vector as a representative. Let $F$ denote the set of 15 unit inputs together with the 46 representatives ($|F| = 61$).

- If $N \le 94$, there are at most 5 extra gates.
- If $N = 95$, there are exactly 6 extra gates.

## 2. Selected Gates That Require Extra Operands

First select representatives $1, 2, 3, 4, 5, 6$. The finite check confirms none of them equals a signed sum or difference of two elements of $F$.

For the second case ($N = 95$, depth at most 4), unrolling output 4 into a binary tree gives at most $2^4 = 16$ leaves. Because $\sum_{i=1}^{58} |W_{i,4}| = 15$, any extra leaf would cancel against another leaf of opposite sign, forcing at least 17 leaves. Thus the unrolled tree has exactly 15 leaves. Products 24 and 26 have coefficient 0 in output 4, so no path in the original circuit connects them to output 4. In the transpose, formal variable 4 cannot reach representative gate 24 or representative gate 26.

Let $H \in \{24, 26\}$ be whichever representative appears earlier in topological order. Within $F$, the only two-element signed representations of $w_{24}$ are $\{19, 34\}$ and $\{26, 37\}$, and the only one for $w_{26}$ is $\{24, 37\}$. Any representation using the other gate violates topological order. Because both $w_{19}$ and $w_{34}$ have nonzero coordinate 4, using $\{19, 34\}$ creates a forbidden path from output 4 to $H$. Therefore $H$ also requires at least one extra gate as a direct operand. Add $H$ to the selected set.

In both cases we obtain $s \in \{6, 7\}$ selected gates while the number of extra gates $e$ satisfies $e < s$, and every selected gate uses at least one extra gate as a direct operand.

## 3. Graph Reduction to Short Vector Relations

Create one vertex for each extra gate plus a single base vertex $0$. Each selected gate becomes an undirected edge: connect its two extra operands if both are extra, or connect its single extra operand to vertex $0$ (recording the partner in $F$). Retain parallel edges, repeated operands, and signs. Every edge expresses a signed binary sum equal to its label vector.

The following argument also applies to the extended set in Section 5. Each table uses at most 7 selected labels. The finite check verifies that no signed sum of 1, 2, or 3 distinct labels is congruent to $0 \pmod 2$. On a cycle avoiding vertex $0$, each extra operand appears twice, so the modulo-2 sum of edge labels along the cycle vanishes. Hence every cycle avoiding $0$ has at least 4 edges (excluding lengths 1 and 2).

- **Simple cycle through $0$.** Eliminating adjacent extra-gate variables along the cycle expresses a signed sum of distinct labels as a signed sum of two vectors in $F$. (This includes two parallel edges connecting $0$ to one extra gate.)
- **Simple cycle avoiding $0$.** Eliminating along the cycle either cancels the last variable (giving a nonempty signed zero sum of labels, ruled out by the table) or leaves twice that variable. If the cycle lies in the connected component of $0$, substituting along a shortest path from the cycle to $0$ yields a linear combination of distinct labels equal to twice a vector in $F$, with coefficients $\pm 1$ on the cycle and $\pm 2$ on the disjoint path. The table rules this out as well.
- **Component avoiding $0$.** If a component avoiding $0$ has more edges than vertices, it contains two independent fundamental cycles. Assign each edge the negation of the product of its two endpoint signs. Eliminating around a cycle cancels the starting variable iff the product of edge marks on the cycle is $+1$. If both cycles had product $-1$, their symmetric difference would have product $+1$ and would decompose into edge-disjoint simple cycles of length at least 4. With at most 7 edges total, that symmetric difference can be only one simple cycle, again producing a forbidden zero sum.

If the component containing $0$ were a tree, its edge count would equal its number of extra vertices. Because total edges $s$ exceed total extra vertices $e$, at least one of the three cases above occurs. Only a simple cycle through $0$ remains possible.

## 4. Unique Four-Edge Exception in the First Stage

For each $H \in \{24, 26\}$, enumerate all coefficient vectors in $\{0, \pm 1, \pm 2\}^7$ on labels $(1, 2, 3, 4, 5, 6, H)$ with at least one entry in $\{\pm 1\}$. (Setting the coefficient of $H$ to 0 covers the $N \le 94$ case.) Test against zero, against $2f$ for $f \in F$ when any coefficient is $\pm 2$, and against $\pm f_1 \pm f_2$ (allowing $f_1 = f_2$) for $f_1, f_2 \in F$ when all coefficients lie in $\{0, \pm 1\}$.

Single-label representations were excluded in Section 2. Two-label matches whose endpoints equal those same two labels cannot form a valid cycle, because the later selected gate cannot serve as an operand of itself or of an earlier gate. The only remaining match is:

    w_1 - w_3 - w_4 + w_5 = -2 w_23.

Hence the cycle leaves $0$ and returns to $0$ through three distinct extra gates, using $w_{23}$ at both ends. Order the four edges along the cycle as $a, b, c, d$ (a permutation of $1, 3, 4, 5$), and set $v_1 = w_1$, $v_3 = -w_3$, $v_4 = -w_4$, $v_5 = w_5$. After eliminating internal extra gates and normalizing overall sign, both endpoints carry coefficient $-1$, fixing the three extra directions:

    q_0 = w_23 + v_a
    q_1 = q_0 + v_b
    q_2 = q_1 + v_c = -w_23 - v_d.

This ordering follows the graph cycle and need not match execution order.

## 5. Closing the Four-Edge Exception

Add $q_0, q_1, q_2$ to $F$. Across all 24 permutations of $(1, 3, 4, 5)$, these three vectors are pairwise distinct and lie outside the original $F$, yielding an extended set $F'$ of size 64. Now select $\{2, 6, q_0\}$ (plus $H$ when $N = 95$ and depth $\le 4$). The remaining extra-gate count is at most 2 (or 3), still strictly smaller than the number of selected gates 3 (or 4).

Re-run the Section 3 check over all $24 \times 2 = 48$ extended tables. Labels 2 and 6 have no two-element representation in $F'$, and $H$ still has only the representations listed in Section 2. For $q_0$, the only two-element representations in $F'$ are $\{a, 23\}$ and $\{b, q_1\}$. However, representatives $a$ and $b$ already use $q_0$ as a direct operand and therefore cannot produce $q_0$. Thus every newly selected gate still requires at least one remaining extra gate.

All 48 extended tables rule out every nonempty zero sum, every $\pm 2$ path relation, and every non-tautological cycle relation. No cycle required by Section 3 exists, completing the proof by contradiction.

## 6. Finite Relation Verification

Three independent implementations check the exact finite tables:

- `verifiers/incidence.cpp` uses recursive enumeration over 15-coordinate integer arrays.
- `verifiers/radix.cpp` packs 15 signed coordinates in base 256 inside signed 128-bit integers (`__int128`) and probes from the right-hand sides. Original coordinates lie in $\{-1, 0, 1\}$; the three added vectors $q_0, q_1, q_2$ have coordinate magnitude at most 4. Every checked difference has coordinate magnitude at most $2 \cdot 7 \cdot 4 + 2 \cdot 4 = 64 < 128$, so no cross-byte carry occurs.
- `verifiers/cuts.py` verifies the same relations using Python integer tuples.

| Quantity | Count |
|---|---:|
| Relation tables ($2 + 24 \times 2$) | 50 |
| Maximum coefficient vector length | 7 |
| Candidate vectors ($2 \cdot 5^7 + 48 \cdot 5^4$) | 186,250 |
| Vectors with at least one $\pm 1$ entry | 177,988 |
| Two-label tautology matches | 1,320 |
| Anchor $H$ direct-representation matches | 150 |
| Neighbor $q_0$ representation matches | 192 |
| First-stage four-edge exception matches | 4 |

Match counts include both overall signs. Run `bash reproduce_all.sh` to verify all three implementations and destructive negative controls.
