# DBMS Previous Year Exam Questions (PYQs)

## PYQ 1 — Normalization: 3NF vs BCNF & Lossless Join (topic_id: normalization)
**Question:** Consider relation $R(A, B, C, D)$ with FDs $F = \{AB \to C, C \to D, D \to A\}$. Find all candidate keys, determine the highest normal form of $R$, and check if decomposition $R_1(A, B, C)$ and $R_2(C, D)$ is lossless and dependency-preserving.
**Solution Key:**
- $B$ is not on any RHS, so $B$ is essential. $(AB)^+ = ABCD$, $(BC)^+ = BCDA$, $(BD)^+ = BDAC$. Candidate keys: $AB, BC, BD$. All attributes $A, B, C, D$ are prime!
- Since every attribute is prime, $R$ satisfies **3NF** (even for $C \to D$ and $D \to A$, RHS is prime).
- However, $C$ and $D$ are not superkeys, so $R$ violates **BCNF**.
- For $R_1(ABC)$ and $R_2(CD)$: common attribute is $C$. $C^+ = \{C, D, A\}$, which does NOT contain $ABC$, wait: $C^+ = \{C, D, A\} \supseteq \{C, D\} = R_2$! Since $(R_1 \cap R_2)^+ \supseteq R_2$, the join is **lossless**.
- Dependency preservation: $AB \to C$ is in $R_1$, $C \to D$ is in $R_2$, but $D \to A$ spans $R_2$ and $R_1$ and is lost unless checked in closure — $D \to A$ is NOT preserved by $F_1 \cup F_2$.

## PYQ 2 — Normalization: Partial Dependency & 2NF (topic_id: normalization)
**Question:** Relation `Enroll(StudentID, CourseID, StudentName, Grade)` has FDs `{StudentID, CourseID} -> Grade` and `StudentID -> StudentName`. Why is it not in 2NF?
**Solution Key:**
- The only candidate key is `{StudentID, CourseID}`. `StudentName` is a non-prime attribute depending only on `StudentID` (a proper subset of the candidate key). This is a **partial dependency**, violating 2NF. Decompose into `Student(StudentID, StudentName)` and `Enroll(StudentID, CourseID, Grade)`.

## PYQ 3 — Transactions: Conflict Serializability (topic_id: transactions)
**Question:** Check whether schedule $S: R_1(X), R_2(X), W_1(X), W_2(X)$ is conflict serializable.
**Solution Key:**
- Conflicts: $R_2(X) \to W_1(X)$ gives edge $T_2 \to T_1$. $R_1(X) \to W_2(X)$ gives edge $T_1 \to T_2$.
- Since $T_1 \to T_2 \to T_1$ forms a cycle in the precedence graph, $S$ is **NOT conflict serializable**.

## PYQ 4 — Indexing: B+ Tree Order Calculation (topic_id: indexing)
**Question:** If block size is 1024 bytes, search key is 12 bytes, and block pointer is 8 bytes, what is the maximum order $p$ (number of block pointers) of a B+ tree internal node?
**Solution Key:**
- $p \cdot 8 + (p - 1) \cdot 12 \le 1024 \implies 20p - 12 \le 1024 \implies 20p \le 1036 \implies p = 51$.

## PYQ 5 — SQL: WHERE vs HAVING & NOT IN with NULLs (topic_id: sql_joins)
**Question:** Why does `SELECT name FROM Emp WHERE dept_id NOT IN (SELECT dept_id FROM Dept)` return 0 rows when `Dept` has one row with `dept_id IS NULL`?
**Solution Key:**
- `NOT IN` expands to `dept_id != d1 AND dept_id != NULL`. Because `dept_id != NULL` evaluates to `UNKNOWN`, the `AND` never becomes `TRUE`. Use `NOT EXISTS` instead.

## PYQ 6 — ER Model: Weak Entity & M:N Mapping (topic_id: er_model)
**Question:** How many minimum tables are required to map an ER diagram with two strong entities `Course`, `Student`, an M:N relationship `Enrolls(grade)`, and a weak entity `Dependent` owned by `Student`?
**Solution Key:**
- 4 tables: `Course`, `Student`, `Enrolls(student_id, course_id, grade)`, and `Dependent(student_id, dep_name, ...)`.
