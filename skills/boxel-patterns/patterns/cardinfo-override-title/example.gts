import { CardDef, field, contains } from '@cardstack/base/card-api';
import StringField from '@cardstack/base/string';
import NumberField from '@cardstack/base/number';
import { expression } from '@cardstack/bxl';

// 🧩 PATTERN: cardTitle override — cardInfo.name first, then primary field, then default.
//
// This is the canonical form. Catalog cards vary; this combines the best of them.

// === Example 1: Card with a single primary identifier ================

export class BlogPost extends CardDef {
  static displayName = 'Blog Post';

  @field headline = contains(StringField);

  // 1) Respect user-entered cardInfo.name first.
  // 2) Fall back to the primary field.
  // 3) Final fallback — the default behavior. cardDisplayName() is the
  //    type's display name ('Blog Post'), a subclass's own when it sets one.
  @field cardTitle = contains(StringField, {
    computeVia: expression(
      'IF(LEN(TRIM(CardInfo.Name)) > 0, CardInfo.Name, IF(LEN(TRIM(Headline)) > 0, TRIM(Headline), "Untitled " & cardDisplayName()))',
    ),
  });
}

// === Example 2: Card with composite identity (multiple fields) ========

export class Person extends CardDef {
  static displayName = 'Person';

  @field firstName = contains(StringField);
  @field lastName  = contains(StringField);

  // TEXTJOIN with TRUE skips a blank first or last name.
  @field cardTitle = contains(StringField, {
    computeVia: expression(
      'IF(LEN(TRIM(CardInfo.Name)) > 0, CardInfo.Name, IF(LEN(TEXTJOIN(" ", TRUE, TRIM(FirstName), TRIM(LastName))) > 0, TEXTJOIN(" ", TRUE, TRIM(FirstName), TRIM(LastName)), "Untitled " & cardDisplayName()))',
    ),
  });
}

// === Example 3: Computed description in addition to cardTitle =========

export class Recipe extends CardDef {
  static displayName = 'Recipe';

  @field totalMinutes = contains(NumberField);
  @field servings     = contains(NumberField);

  @field cardDescription = contains(StringField, {
    computeVia: function (this: Recipe) {
      if (this.cardInfo?.summary?.trim()?.length) {
        return this.cardInfo.summary;
      }
      let pieces: string[] = [];
      if (this.totalMinutes) pieces.push(`${this.totalMinutes} min`);
      if (this.servings)     pieces.push(`${this.servings} servings`);
      return pieces.join(' · ');
    },
  });
}

// === Example 4: Static title (singleton-style card) ===================

export class Blackjack extends CardDef {
  static displayName = 'Blackjack';

  @field score = contains(NumberField);

  // No user-facing title to compute from. Static is appropriate here.
  @field cardTitle = contains(StringField, {
    computeVia: function (this: Blackjack) {
      return 'Blackjack';
    },
  });
}
