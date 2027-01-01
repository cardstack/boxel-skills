# Boxel Ontology & Domain Modeling (OntoClean · UFO · DDD → BoxelIR)

Run this **5-Gate Decision Law** before authoring or refining any CardDef, FieldDef, or Component in a workspace. Its purpose is to make the right architectural move — **Reuse**, **Specialize (`extends`)**, **Compose (`linksTo` / `contains`)**, **Push Down (`FieldDef`)**, or **Component-Only Edit** — deterministic on every agent call.

## 1. The Ontological Map (Theory → Boxel & BoxelIR)

| Concept (UFO / OntoClean / DDD) | Meta-Properties | Exact Boxel / BoxelIR Construct | Right Move | Anti-Pattern to Refuse |
| --- | --- | --- | --- | --- |
| **Bounded Context** *(DDD)* | Trust & language boundary | **Realm** (`realm.json`, `RealmPolicy`) | Split realms when PII/authority posture diverges (e.g., HR/People vs. public Directory). | Mixing sensitive PII and public directory cards in one realm. |
| **«Kind» / Aggregate Root** | `+R` rigid, `+I` own URL | **`CardDef`** + `@operation` invariants | Independent lifecycle & identity (`Customer`, `WorkOrder`, `Organization`). | Flattening `customerName` / `customerEmail` strings onto another card instead of `linksTo(Customer)`. |
| **«Subkind»** | `+R` permanent specialization | **`class Sub extends Parent`** (`CardDef` or `FieldDef`) | True rigid *is-a* (`EuPurchaseOrder extends PurchaseOrder`, `EmergencyWorkOrder extends WorkOrder`, `UsdAmountField extends NumberField`). Inherits fields, `@operation`s, and polymorphic queries! | Copy-pasting a sibling CardDef instead of `extends` — OR using `extends` for a temporary state. |
| **«Phase»** | `~R` temporary state | **`enumField` + `@operation`** (or `VariantDef`) — **NEVER `extends`!** | Lifecycle stages on the SAME card URL (`Draft → Sent → Paid`, `Open → Mitigated → Resolved`). | `PaidInvoice extends Invoice` (violates Rigidity — an instance cannot switch classes mid-life). |
| **«Role»** | `~R, +D` contextual hat | **`linksTo` edge + `RealmPolicy` (`actor()`)** | One `Person` can play `Teacher`, `Parent`, and `Approver` simultaneously via relationships/grants. | `Teacher extends Person` + `Parent extends Person` forcing duplicate person cards. |
| **«Relator»** | `+I, +D` reified relation | **Mediator `CardDef`** linking participants | Relationship with its own timestamps, receipts, or operations (`Holding` mediating `Slip ↔ Place`, `Enrollment` mediating `Student ↔ Classroom`). | Parallel arrays on both entities or stuffing relationship facts onto an unrelated card. |
| **«Quality» / Value Object** | `-I` equality by value | **Base `FieldDef` (`@cardstack/base/*`) or shared realm `FieldDef`** (`contains`) | Unit/formatting semantics or cohesive value clusters (`AmountWithCurrency`, `AddressField`, `MoneyField`, `PricingBreakdownField`, `SignSpecField`). Owns its own `atom`/`embedded`/`edit` formats! | Repeating 3+ raw `StringField`/`NumberField` fields across sibling cards. |
| **«Mixin / Category»** | `-I` cross-cutting contract | **`TraitDef` (`boxel-ir/1.1`)** or capability base (`SignableCard`) | Shared fields + `@operation`s across disjoint Kinds without artificial inheritance chains. | Deep forced inheritance just to share one field or action. |
| **Presentation Shell** | Zero domain schema | **Glimmer `Component` (`./components/*.gts`) + Pret UI + `WidgetDef`** | Visual/layout reuse (`<DocumentShell>`, `<SlipSheet>`, `<StatusBanner>`). | Creating a `CardDef` subclass for a layout tweak, OR copy-pasting 100+ lines of template chrome across siblings. |

## 2. The Five-Gate Decision Tree (Run In Order)

1. **Gate 1 — Reuse First:** Check `@cardstack/base/*` (`DateField`, `DateTimeField`, `EmailField`, `PhoneNumberField`, `UrlField`, `AddressField`, `AmountWithCurrency`, `PercentageField`, `MarkdownField`), `@cardstack/catalog/*`, and **every existing `.gts` in the workspace**. Import and reuse before authoring anything new.
2. **Gate 2 — Restraint (Component-Only vs. Schema Change):** If the user asks to change layout, visual polish, accessibility, or control placement *without* new persistent domain facts → **edit or extract a Glimmer `Component` or format template ONLY.** Keep `@field`s and `@operation`s 100% untouched.
3. **Gate 3 — Classify New Concepts (OntoClean):**
   - Permanent specialization of an existing workspace CardDef/FieldDef (`+R`) → **`extends`** (inherit parent fields & ops; declare ONLY what is new or specialized!).
   - Temporary state (`~R`) → **`enumField` + `@operation`**, never `extends`.
   - Relationship with its own lifecycle/timestamps/receipts (`+I, +D`) → **Relator `CardDef`**.
   - Value/unit/cluster without independent identity (`-I`) → **Base or realm-shared `FieldDef`**.
   - **Zero denormalized link shadows:** Never store `customerName` or `studentInitials` beside `linksTo(Customer)` / `linksTo(Student)` — compute via BXL (`Customer.CardTitle`) or delegate `<@fields.customer @format='atom' />`.
4. **Gate 4 — Rule of Two (Push-Down Threshold):**
   - When **≥ 2 cards** repeat a cohesive cluster of **≥ 3 fields** (e.g., subtotal/tax/currency/discount or color/finish/spec) → **push down** into one shared `FieldDef` module and compose it via `contains(...)`.
   - When **≥ 2 sibling cards** share > 40 lines of structural chrome → **extract** a shared Glimmer `Component` under `./components/`.
5. **Gate 5 — Hyloop Multi-Beat Self-Refinement:**
   - **Beat 1:** Establish clean Kinds, Relators, Value Objects, and working UI.
   - **Critique Pass:** Audit across *all* workspace files for: (a) missed Base/workspace reuse, (b) repeated multi-field clusters, (c) denormalized `fooName` shadow fields beside `linksTo(Foo)`, (d) copy-pasted siblings that should `extends` or share a `<Shell>`, (e) illegal Phase subclasses, and (f) unnecessary schema churn on UI-only edits.
   - **Beat 2:** Execute surgical refactoring (push down, specialize, compose, or extract component) without breaking existing card data contracts.
