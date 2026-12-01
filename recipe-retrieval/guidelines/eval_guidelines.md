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

### Q101 · Ingredients only

**Query:** mushrooms, spinach, eggs

**Narrative:** The user has fresh mushrooms, a bag of spinach and eggs and wants a meal that needs no other shopping. Fresh or canned mushrooms both count. Any dish type is fine.

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] (add after judging) | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q103 · Ingredients only

**Query:** chicken thighs, potatoes, carrots

**Narrative:** The user has chicken thighs, potatoes and carrots and wants a hearty dinner that uses all three. Canned soups count as extras.

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] (add after judging) | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q104 · Ingredients only

**Query:** sausage, potatoes, green beans

**Narrative:** The user has sausage, potatoes and green beans and wants a one-dish dinner that uses all three. Any kind of sausage counts.

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] (add after judging) | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q106 · Ingredients only

**Query:** bacon, potatoes, eggs, cheddar cheese

**Narrative:** The user has bacon, potatoes, eggs and a block of cheddar and wants a breakfast or brunch dish that uses all four.

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] (add after judging) | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q107 · Ingredients only

**Query:** sweet potato, black beans

**Narrative:** The user has a sweet potato and a can of black beans and wants a vegetarian meal that uses both. Tortillas, avocado and fresh herbs count as extras.

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] (add after judging) | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q108 · Ingredients only

**Query:** pork chops, apples

**Narrative:** The user has pork chops and a few apples and wants a dinner that pairs them. Applesauce and apple juice are not apples and count as extras.

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] (add after judging) | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q110 · Ingredients only

**Query:** zucchini, carrots, eggs

**Narrative:** The user has zucchini, carrots and eggs and wants a dish that uses all three, savoury or baked. Flour, sugar and other pantry staples are assumed to be on hand.

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] (add after judging) | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q111 · Ingredients and time

**Query:** eggs, bacon, cheddar cheese, 15 minutes

**Narrative:** The user wants a quick breakfast from eggs, bacon and cheddar, ready within 15 minutes including cooking the bacon.

**Constraints:** time limit 15 min (over 18.75 min is a hard violation)

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] (add after judging) | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q112 · Ingredients and time

**Query:** shrimp, garlic, 15 minutes

**Narrative:** The user wants a fast dinner from shrimp and garlic, ready within 15 minutes. Pasta or rice served alongside counts as an extra.

**Constraints:** time limit 15 min (over 18.75 min is a hard violation)

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] (add after judging) | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q114 · Ingredients and time

**Query:** chicken breast, rice, 30 minutes

**Narrative:** The user wants a dinner from chicken breast and uncooked rice, ready within 30 minutes including cooking the rice.

**Constraints:** time limit 30 min (over 37.5 min is a hard violation)

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] (add after judging) | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q115 · Ingredients and time

**Query:** mushrooms, green onions, eggs, 10 minutes

**Narrative:** The user wants a very quick meal from mushrooms, green onions and eggs, such as an omelet or scramble, ready within 10 minutes.

**Constraints:** time limit 10 min (over 12.5 min is a hard violation)

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] (add after judging) | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q116 · Ingredients and time

**Query:** sausage, potatoes, 30 minutes

**Narrative:** The user wants dinner from sausage and potatoes, ready within 30 minutes. Any kind of sausage counts; cooking the potatoes counts toward the limit.

**Constraints:** time limit 30 min (over 37.5 min is a hard violation)

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] (add after judging) | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q117 · Ingredients and time

**Query:** yogurt, bananas, 10 minutes

**Narrative:** The user wants a snack or breakfast from yogurt and bananas, ready within 10 minutes. Smoothies and parfaits are fine; granola and other fruit count as extras.

**Constraints:** time limit 10 min (over 12.5 min is a hard violation)

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] (add after judging) | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q120 · Ingredients and time

**Query:** chicken thighs, potatoes, carrots, 60 minutes

**Narrative:** The user wants a dinner from chicken thighs, potatoes and carrots, ready within 60 minutes. Any appliance is fine; canned soups count as extras.

**Constraints:** time limit 60 min (over 75 min is a hard violation)

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] (add after judging) | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q121 · Ingredients and equipment (required)

**Query:** chicken thighs, potatoes, carrots, slow cooker

**Narrative:** The user wants to start dinner in the slow cooker before work. The recipe must use the slow cooker and all three ingredients; there is no time limit. Canned soups count as extras.

**Constraints:** must use: slow cooker

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] (add after judging) | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q123 · Ingredients and equipment (required)

**Query:** pork chops, apples, slow cooker

**Narrative:** The user wants pork chops cooked with apples in the slow cooker. The recipe must use the slow cooker; there is no time limit.

**Constraints:** must use: slow cooker

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] (add after judging) | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q124 · Ingredients and equipment (required)

**Query:** salmon, lemon, grill

**Narrative:** The user wants grilled salmon with lemon; an outdoor grill or a grill pan both count. Recipes written for the oven do not count.

**Constraints:** must use: grill

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] (add after judging) | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q126 · Ingredients and equipment (required)

**Query:** eggs, cheddar cheese, microwave

**Narrative:** The user only has a microwave at work and wants an egg dish with cheddar. The recipe must use the microwave.

**Constraints:** must use: microwave

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] (add after judging) | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q128 · Ingredients and equipment (required)

**Query:** chickpeas, garlic, lemon, food processor

**Narrative:** The user wants a dip or spread such as hummus from chickpeas, garlic and lemon. The recipe must use a food processor; recipes that offer a blender as an alternative count. Tahini counts as an extra.

**Constraints:** must use: food processor

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] (add after judging) | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q129 · Ingredients and equipment (excluded)

**Query:** chicken breast, broccoli, no oven

**Narrative:** The user has no working oven and wants a dinner from chicken breast and broccoli. Stovetop, microwave and slow cooker are fine.

**Constraints:** must not use: oven

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] (add after judging) | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q130 · Ingredients and equipment (excluded)

**Query:** potatoes, bacon, cheddar cheese, no stovetop

**Narrative:** The user's stovetop is broken and they want a dish from potatoes, bacon and cheddar. The oven, microwave and slow cooker are fine; cooking the bacon in a skillet does not count.

**Constraints:** must not use: stovetop

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] (add after judging) | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q131 · Ingredients, time and equipment

**Query:** eggs, cheddar cheese, 5 minutes, microwave

**Narrative:** The user wants a microwave egg dish with cheddar, ready within 5 minutes. The recipe must use the microwave.

**Constraints:** time limit 5 min (over 6.25 min is a hard violation); must use: microwave

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] (add after judging) | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q132 · Ingredients, time and equipment

**Query:** salmon, lemon, 30 minutes, grill

**Narrative:** The user wants grilled salmon with lemon, ready within 30 minutes including any marinating. An outdoor grill or a grill pan both count.

**Constraints:** time limit 30 min (over 37.5 min is a hard violation); must use: grill

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] (add after judging) | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q133 · Ingredients, time and equipment

**Query:** potatoes, bacon, cheddar cheese, 60 minutes, no stovetop

**Narrative:** The user's stovetop is broken and they want a dish from potatoes, bacon and cheddar, ready within 60 minutes. The oven and microwave are fine; cooking the bacon in a skillet does not count.

**Constraints:** time limit 60 min (over 75 min is a hard violation); must not use: stovetop

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] (add after judging) | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q134 · Ingredients, time and equipment

**Query:** chicken breast, broccoli, rice, 30 minutes, no oven

**Narrative:** The user wants a stir-fry or skillet dinner from chicken breast, broccoli and uncooked rice, ready within 30 minutes including cooking the rice, without the oven.

**Constraints:** time limit 30 min (over 37.5 min is a hard violation); must not use: oven

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] (add after judging) | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q135 · Ingredients, time and equipment

**Query:** apples, oats, 10 minutes, microwave

**Narrative:** The user wants a quick breakfast from apples and oats made in the microwave, ready within 10 minutes.

**Constraints:** time limit 10 min (over 12.5 min is a hard violation); must use: microwave

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] (add after judging) | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q139 · Ingredients, time and equipment

**Query:** sausage, potatoes, 45 minutes, oven

**Narrative:** The user wants a sheet-pan or baked dinner from sausage and potatoes, ready within 45 minutes. The recipe must use the oven.

**Constraints:** time limit 45 min (over 56.25 min is a hard violation); must use: oven

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] (add after judging) | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |

### Q140 · Ingredients, time and equipment

**Query:** bananas, yogurt, 5 minutes, blender

**Narrative:** The user wants a smoothie from bananas and yogurt, ready within 5 minutes. The recipe must use a blender; milk and ice are pantry staples.

**Constraints:** time limit 5 min (over 6.25 min is a hard violation); must use: blender

| Recipe | Judgment | Grade |
| --- | --- | --- |
| [ID] (add after judging) | | 2 |
| [ID] | | 1 |
| [ID] | | 0 |
