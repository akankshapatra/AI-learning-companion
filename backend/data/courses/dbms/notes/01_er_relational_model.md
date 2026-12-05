# ER & Relational Model
topic_id: er_model

## Entity Sets, Attributes & Weak Entities
An Entity-Relationship (ER) diagram models real-world objects (entities) and associations (relationships).
- **Strong Entity Set:** Has a primary key that uniquely identifies each entity independently.
- **Weak Entity Set:** Lacks sufficient attributes to form a primary key on its own. It depends on an **identifying (owner) strong entity** via an identifying relationship (double diamond) and uses a **partial key (discriminator)** shown with a dashed underline.
- **Attribute Types:** Simple vs composite, single-valued vs multivalued (double oval), and derived attributes (dashed oval, e.g., `age` derived from `dob`).

## Cardinality & Participation Constraints
- **Cardinality Ratios:** One-to-One (1:1), One-to-Many (1:N), Many-to-One (N:1), and Many-to-Many (M:N).
- **Total Participation (Double Line):** Every entity in the entity set must participate in at least one relationship instance (e.g., every `Order` must belong to a `Customer`).
- **Partial Participation (Single Line):** Some entities may not participate in the relationship.

## ER to Relational Table Mapping Rules
1. **Strong Entity:** Becomes a table with all simple attributes; composite attributes are flattened into their simple components.
2. **Weak Entity:** Becomes a table containing its own attributes plus the primary key of the owner entity as a foreign key (`ON DELETE CASCADE`). The primary key is `{owner_pk, partial_key}`.
3. **1:N Relationship:** Merge the primary key of the `1`-side into the `N`-side table as a foreign key (no separate relationship table needed unless it has heavy optionality).
4. **M:N Relationship:** Always requires a **separate junction table** whose primary key is the composite of both participating primary keys, plus any relationship attributes.
5. **Multivalued Attribute:** Requires a separate table `(entity_pk, attribute_value)` with both columns forming the primary key.

## Keys & Integrity Constraints
- **Superkey:** Any set of attributes that uniquely identifies a tuple.
- **Candidate Key:** A minimal superkey (no proper subset is a superkey).
- **Primary Key:** Chosen candidate key (cannot be NULL — **Entity Integrity**).
- **Foreign Key:** Attribute(s) referencing a primary/candidate key of another table (must match an existing value or be NULL — **Referential Integrity**).
