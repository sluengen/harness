# Writing a proposal's boundary, risks and breakdown

Load this when writing a proposal's *Not doing*, *Risks* or *Breakdown*, or filing tickets from one. `templates/proposal.md` gives the sections and the breakdown line's fields; this file is how to fill them.

## Not doing

*Not doing* records the capabilities cut, and *Options* the alternatives considered. They are different sets, and the second is the one that leaks: *Not doing* is the boundary the spawned tickets inherit, and a boundary reconstructed one ticket at a time widens.

## Price both levers of a symmetric pair

Where the options offer mirror levers — raise or lower a bound, add or remove a step, loosen or tighten a rule — *Risks* states what goes wrong under each, the favoured lever and its mirror alike. The decider weighs the pair only through what is written, and a risk left unstated for the mirror returns after acceptance as a second ticket.

## Order the breakdown by cost of being wrong, not by what ships alone

Dependency decides the order. Where the work introduces a shape that is expensive to unpick, that shape is item 1, held for the operator, and the items building on it declare a dependency on it. It is a real change rather than a spike: it ships the shape as an executable artefact — types, schema, migration, interface — with the tests that hold it, and records the decision in the spec it governs, so the agents get something to build against and the operator gets something to hold an opinion on. Four dimensions decide whether a shape earns that position, and any one of them fires it.

| Dimension | Fires when | Does not fire when |
|---|---|---|
| **Migration** | Data already written must be transformed rather than dropped, including seed data, dev state, and any deployed instance somebody relies on | Nothing has been stored in the shape yet |
| **Blast** | Changing it fans out across call sites, the way restructuring keys touches every query | It sits behind one interface |
| **Access** | The shape decides how it can be queried, so getting it wrong surfaces as a rewrite under load rather than a bug to revert | Access patterns are unaffected |
| **Comprehension** | The operator cannot steer the work without seeing the shape first, and would otherwise reconstruct the model from a diff to hold an opinion | The shape is evident from the ticket |

Adding a column fires none of them and is ordered by dependency like anything else; restructuring tables and keys fires the first three; a new entity's primary shape usually fires access and comprehension. Three of the four are stage-independent — only migration softens before a product has users, and only partly, because seed data and dev state are still data — so this test fires regularly rather than seldom. The stage line calibrates how much gets built; it does not calibrate whether the shape gets decided.

## Separable or sequential

An item is **separable** when it has a checkable outcome of its own, whether or not later items depend on it; an item the four-dimension test fires is separable by construction, which is what keeps a held foundation out of the item built on it. It is a **sequential step** when it is one step of a change whose interim state nothing pulls but the next step — a slice of a migration, an annotation whose only reader is the edit that follows it. A run of sequential steps files as one ticket and each separable item as its own (`tracker` → *`create`*). The declaration decides how the items file, not how finely the proposal may think, so describe as many slices as the work needs. Dependency between separable items stays in the tracker's native fields.

## Give each deletion to exactly one item

Where the work retires a command, a file, a rule or a field, one breakdown item owns removing it, and any other item that needs it gone declares a dependency on that one. Two items each told to delete the same thing race: whichever lands second carries a criterion already met.

## Shared operands

Two items cut from one tip that write one operand — a function, a component, a file, a schema, a numbered sequence like migration ordinals — are each right against the base and wrong against each other, and the first place they meet is the landing or the review. Settle each one in the breakdown: the later item declares a dependency on the earlier. Items whose code is disjoint share no operand and stay parallel.

## A removal names what it orphans

An item that removes the last caller of a component, helper, file or piece of state leaves that thing with no caller, and nothing in the tree reports it. Name each orphan in the item, and give its deletion to that item or name the item that owns it, under the one-owner rule above. A removed surface's own state and helpers are its orphans, so an item that takes a card off a screen owns the card's state or names the sibling that does.

## Restate each cross-cutting rule in every item it binds

A rule the Recommendation sets for the whole change, such as *every tab, filter and selected row lives in the URL*, reaches a builder only through the item that builder is handed, because a child spec is cut from its item and never from the Recommendation. Write the rule out whole in each item whose work it governs, not in part and not by reference to the item that stated it first.
