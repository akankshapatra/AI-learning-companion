# Indexing & B+ Trees
topic_id: indexing

## Dense vs Sparse, Primary & Clustering Indexes
- **Primary Index:** Built on the ordering key field of a sequentially ordered data file; can be **sparse** (one index entry per data block/anchor record).
- **Clustering Index:** Built on a non-key ordering field where records with the same field value are grouped together.
- **Secondary Index:** Built on a non-ordering field; must be **dense** (one index entry per record in the data file) because data is not sorted by that field.

## B+ Tree Structure & Node Capacity
- **Internal Nodes:** Store only search keys and block pointers (`P_i`). No data record pointers in internal nodes, allowing higher **fan-out** ($p$) and shallower tree height.
- **Leaf Nodes:** Store `(search_key, record_pointer)` pairs and are linked together sequentially via a **sibling pointer** (`next_leaf`), enabling fast range scans without traversing back up the tree.
- **Order Calculations (Common Exam Numericals):**
  - For an internal node of block size $B$, key size $K$, and block pointer size $P$: $p \cdot P + (p - 1) \cdot K \le B$.
  - Minimum keys in non-root internal node: $\lceil p/2 \rceil - 1$ keys (and $\lceil p/2 \rceil$ pointers).

## Insertion, Node Splits & Deletion
- When a leaf node overflows (exceeds max keys), split it into two leaves, keep the middle/right-start key in the leaf, and **copy up** that key to the parent internal node.
- When an internal node overflows, split it and **push up** (move, do not copy) the middle key to the parent.

## Hash Indexing vs B+ Trees
- **Hash Indexes (Static / Extendible / Linear Hashing):** $O(1)$ average lookup for exact equality predicates (`WHERE id = 42`), but terrible for range queries (`WHERE age BETWEEN 20 AND 30`) or prefix matching.
- **B+ Trees:** $O(\log_p N)$ lookup for both equality and range queries, plus ordered traversal via linked leaves.
