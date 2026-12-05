# Transactions, ACID & Concurrency Control
topic_id: transactions

## ACID Properties & Transaction States
- **Atomicity:** All operations of a transaction succeed or none take effect (ensured by Recovery Manager via Undo logging).
- **Consistency:** A transaction transforms the database from one valid state to another (integrity constraints preserved).
- **Isolation:** Concurrent transactions execute without interfering with each other's intermediate results (ensured by Concurrency Control).
- **Durability:** Once committed, changes survive system crashes (ensured by Redo logging / WAL).
- **States:** Active $\to$ Partially Committed $\to$ Committed, or Active/Partially Committed $\to$ Failed $\to$ Aborted (Rolled Back).

## Conflict Serializability & Precedence Graph
- Two operations conflict if they belong to **different transactions**, access the **same data item**, and **at least one is a Write** (`R-W`, `W-R`, `W-W`).
- **Conflict Equivalence:** One schedule can be transformed into another by swapping adjacent non-conflicting operations.
- **Precedence (Serialization) Graph:** Draw a directed edge $T_i \to T_j$ if an operation of $T_i$ conflicts with and precedes an operation of $T_j$.
- **Theorem:** A schedule is **conflict serializable** if and only if its precedence graph is **acyclic** (contains no cycles). Topological sort gives an equivalent serial schedule.
- **View Serializability:** Strictly weaker than conflict serializability; every conflict-serializable schedule is view-serializable, but blind writes can make a non-conflict-serializable schedule view-serializable.

## Two-Phase Locking (2PL) & Deadlock Control
- **Basic 2PL:** Growing phase (acquire locks, no releases) followed by Shrinking phase (release locks, no acquisitions). Guarantees conflict serializability, **but does not prevent deadlocks or cascading aborts**.
- **Strict 2PL:** Holds all **exclusive (X) locks until commit/abort**. Prevents cascading aborts and ensures strictness.
- **Deadlock Prevention (Timestamp-based):**
  - **Wait-Die (Non-preemptive):** Older transaction waits for younger; younger requesting lock held by older aborts ("dies").
  - **Wound-Wait (Preemptive):** Older transaction forces younger to abort ("wounds"); younger waits for older.

## Recoverable & Cascadeless Schedules
- **Recoverable Schedule:** If $T_j$ reads a value written by $T_i$, then $T_i$ must commit **before** $T_j$ commits.
- **Cascadeless (ACA) Schedule:** A transaction can only read values written by **already committed** transactions (prevents dirty reads and cascading rollbacks). Every cascadeless schedule is recoverable.
