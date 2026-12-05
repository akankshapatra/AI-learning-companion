# Functional Dependencies & Normal Forms (1NF-BCNF)
topic_id: normalization

## Attribute Closure & Candidate Key Finding
A functional dependency (FD) $X \to Y$ means that if two tuples agree on attribute set $X$, they must agree on $Y$.
- **Attribute Closure ($X^+$):** Start with $X^+ = X$, then repeatedly add $Y$ whenever there is an FD $A \to B$ with $A \subseteq X^+$.
- **Candidate Key Algorithm:**
  1. Attributes that never appear on the RHS of any FD **must** belong to every candidate key (essential attributes).
  2. Compute the closure of essential attributes. If it equals all attributes $R$, that is the unique candidate key.
  3. Otherwise, add attributes one by one (BFS) until minimal superkeys are found.
- **Prime Attribute:** Any attribute that is part of *at least one* candidate key. **Non-prime attribute:** Not part of any candidate key.

## 1NF, 2NF & Partial Dependency
- **1NF (First Normal Form):** Every attribute value must be atomic (no repeating groups or nested arrays).
- **Partial Dependency:** Occurs when a non-prime attribute $A$ is functionally dependent on a **proper subset** of a candidate key ($X \to A$ where $X \subset CK$).
- **2NF (Second Normal Form):** Relation is in 1NF and has **no partial dependencies** of non-prime attributes on any candidate key. Note: Single-attribute candidate keys automatically eliminate partial dependencies.

## 3NF & Transitive Dependency
- **Transitive Dependency:** $X \to Y$ and $Y \to A$ where $X$ is a candidate key, $Y$ is not a superkey, and $A$ is a non-prime attribute.
- **3NF Formal Definition:** For every non-trivial FD $X \to Y$ (where $Y \not\subseteq X$):
  1. $X$ is a **superkey**, OR
  2. Every attribute in $Y - X$ is a **prime attribute** (part of some candidate key).
- **Key Property of 3NF:** Every relation schema can ALWAYS be decomposed into 3NF with **both lossless join and dependency preservation**.

## BCNF vs 3NF & Lossless Join Decomposition
- **BCNF (Boyce-Codd Normal Form):** Strictly stronger than 3NF. For every non-trivial FD $X \to Y$, $X$ **must be a superkey** (the prime-attribute exception of 3NF is removed).
- **3NF vs BCNF Trade-off:**
  - BCNF guarantees zero FD-based redundancy, and every schema has a **lossless-join** BCNF decomposition, **but BCNF does NOT always preserve all functional dependencies** (classic example: $R(A, B, C)$ with $\{AB \to C, C \to B\}$ is in 3NF, not BCNF, and decomposing on $C \to B$ loses $AB \to C$).
  - 3NF guarantees **both lossless join and dependency preservation**, at the cost of allowing minor redundancy when a non-superkey determines a prime attribute.
- **Lossless Join Test (Binary Decomposition $R_1, R_2$):** Decomposition of $R$ into $R_1$ and $R_2$ is lossless if and only if $(R_1 \cap R_2)^+$ contains $R_1$ OR $(R_1 \cap R_2)^+$ contains $R_2$ (i.e., the common attributes form a superkey of at least one decomposed table).
- **Dependency Preservation Test:** A decomposition preserves $F$ if $(F_1 \cup F_2 \cup \dots \cup F_k)^+ = F^+$, where $F_i$ is the projection of $F$ onto $R_i$.
