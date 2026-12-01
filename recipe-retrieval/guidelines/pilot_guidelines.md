# Relevance judging guidelines

## Grades

- **2**: uses every query ingredient, nothing beyond pantry staples, and meets every time and equipment constraint.
- **1**: exactly one soft violation.
- **0**: two or more soft violations, or any hard violation.

**Soft violations** (each counts once):

- Each extra ingredient beyond the pantry staples.
- Each query ingredient that is missing.
- Each query ingredient used in a different form (fresh tomatoes for canned, linguine for spaghetti); a pantry staple standing in, such as garlic powder for garlic, is not a violation.
- Stated time over the limit by up to 25%.
- Total time can't be verified because a substantial step gives no duration, such as “cook rice per package directions” (counts once).

**Hard violations** (any one gives grade 0):

- Stated time more than 25% over the limit.
- A required appliance is not used.
- An excluded appliance is used.
- None of the query ingredients are used.

**Sources**:

- Ingredients are judged from the recipe's ingredient-name list only.
- Time and equipment are judged from the directions only.
- Time is the sum of the durations the directions state, including marinating and resting; for a range such as 35–40 minutes the higher number is used.
- Items marked optional count as extras, because the ingredient-name list does not record that they are optional.

## Pantry staples

Assumed to be on hand; never counted as extras. Size, preparation and fat/salt descriptors are ignored ("large eggs", "extra-virgin olive oil", "low-sodium broth").

- **Water**: water, ice, ice cubes, ice water
- **Salt and pepper**: salt, pepper, black pepper, ground black pepper, ground pepper, peppercorns, seasoned salt, seasoning salt
- **Fats and oils**: butter, margarine, oleo, shortening, vegetable shortening, oil, vegetable oil, canola oil, olive oil, corn oil, peanut oil, sunflower oil, safflower oil, cooking oil, salad oil, cooking spray
- **Baking basics**: flour, all-purpose flour, sugar, white sugar, brown sugar, powdered sugar, confectioners sugar, icing sugar, baking soda, baking powder, cornstarch, corn starch, vanilla, vanilla extract
- **Milk and eggs**: milk, egg, eggs, egg whites, egg yolks
- **Onion and garlic**: onion, yellow onion, white onion, red onion, sweet onion, spanish onion, vidalia onion, garlic, garlic cloves, cloves garlic, fresh garlic
- **Dried herbs and spices**: garlic powder, garlic salt, onion powder, dried minced onion, paprika, chili powder, cumin, ground cumin, cinnamon, ground cinnamon, nutmeg, ground nutmeg, ground ginger, ground cloves, allspice, ground allspice, cayenne, cayenne pepper, ground red pepper, red pepper flakes, crushed red pepper, crushed red pepper flakes, dry mustard, ground mustard, oregano, dried oregano, oregano leaves, thyme, dried thyme, thyme leaves, dried basil, dried parsley, parsley flakes, dried rosemary, bay leaf, bay leaves, italian seasoning, dried dill, dill weed
- **Condiments**: ketchup, catsup, mustard, yellow mustard, prepared mustard, dijon mustard, mayonnaise, mayo, soy sauce, worcestershire sauce, hot sauce, hot pepper sauce, vinegar, white vinegar, cider vinegar, apple cider vinegar, distilled white vinegar, honey
- **Broth and bouillon**: broth, stock, chicken broth, beef broth, vegetable broth, chicken stock, beef stock, vegetable stock, bouillon, chicken bouillon, beef bouillon, bouillon cubes, chicken bouillon cubes, beef bouillon cubes, chicken bouillon granules, beef bouillon granules

Everything else is an extra, including fresh herbs, other fresh produce, meat and fish, cheese, cream, sour cream, yogurt, canned soups, seasoning packets and mixes, bottled sauces (salsa, pasta sauce, BBQ sauce), and less common spices (curry powder, garam masala, turmeric, coriander).

## Queries

### Q1 · Ingredients only

**Query:** chickpeas, canned tomatoes, spinach

**Narrative:** The user has a can of chickpeas, a can of diced tomatoes and a bag of spinach and wants a meal that needs as little shopping as possible. Any cuisine or dish type is fine. Pantry staples are assumed to be on hand; any other ingredient counts as an extra.

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q2 · Ingredients only

**Query:** ground beef, potatoes, cheddar cheese, green beans

**Narrative:** The user wants a filling dish that uses ground beef, potatoes, a block of cheddar and green beans. Canned soups and seasoning packets count as extras.

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q3 · Ingredients and time

**Query:** eggs, spinach, feta, 20 minutes

**Narrative:** The user wants a quick breakfast from eggs, spinach and feta, ready within 20 minutes. Any appliance is fine.

**Constraints:** time limit 20 min (over 25 min is a hard violation)

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q4 · Ingredients and time

**Query:** chicken thighs, rice, broccoli, 40 minutes

**Narrative:** The user wants a weeknight dinner from chicken thighs, uncooked rice and broccoli, on the table within 40 minutes including cooking the rice. Marinating time counts toward the limit.

**Constraints:** time limit 40 min (over 50 min is a hard violation)

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q5 · Ingredients and time

**Query:** salmon, lemon, 20 minutes

**Narrative:** The user has salmon fillets and a lemon and wants dinner within 20 minutes. Any appliance is fine. Fresh herbs count as extras.

**Constraints:** time limit 20 min (over 25 min is a hard violation)

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q6 · Ingredients and equipment (required)

**Query:** chicken breast, salsa, black beans, corn, slow cooker

**Narrative:** The user wants to start dinner in the slow cooker before leaving for the day. The recipe must use the slow cooker; also using another appliance is acceptable. There is no time limit. Seasoning packets count as extras.

**Constraints:** must use: slow cooker

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q7 · Ingredients and equipment (excluded)

**Query:** oats, bananas, peanut butter, no oven

**Narrative:** The user has no working oven and wants a snack from oats, ripe bananas and peanut butter. Stovetop, microwave, blender and refrigerator steps are fine.

**Constraints:** must not use: oven

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q8 · Ingredients and equipment (required)

**Query:** zucchini, parmesan, grill

**Narrative:** The user wants a zucchini side dish with parmesan cooked on the grill; an outdoor grill or a grill pan both count. Recipes written for the oven do not count, even if they could be adapted.

**Constraints:** must use: grill

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q9 · Ingredients, time and equipment

**Query:** leftover rice, eggs, green onions, 20 minutes, no oven

**Narrative:** The user has leftover cooked rice, eggs and green onions and wants dinner within 20 minutes without the oven. Recipes that start from uncooked rice count that cooking time.

**Constraints:** time limit 20 min (over 25 min is a hard violation); must not use: oven

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q10 · Ingredients, time and equipment

**Query:** shrimp, garlic, lemon, 30 minutes, grill

**Narrative:** The user wants grilled shrimp with garlic and lemon for dinner, ready within 30 minutes including any marinating. The recipe must cook on a grill; an outdoor grill or a grill pan both count.

**Constraints:** time limit 30 min (over 37.5 min is a hard violation); must use: grill

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |
