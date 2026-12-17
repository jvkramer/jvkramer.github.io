// The family's meal library. The planner copies it into Firebase whenever LIBRARY_VERSION goes up,
// so after any change here, raise LIBRARY_VERSION by one.
//
// Each meal: id (never change it once used), name, time ("quick", "normal" or "long"),
// tags (similar meals don't land on neighbouring days) and, optionally,
// ing: the ingredients, one per line, e.g. "400 g spinach\n2 onions".
// A meal without "ing" keeps whatever ingredients were typed in the app.
// Removing a meal here does not delete it from the planner: delete it in the Meals tab.

export const LIBRARY_VERSION = 16;

export const MEALS = [
  {"id": "veggy-lasagne", "name": "Veggy lasagne", "time": "long", "tags": ["pasta"], "ing": "1 bechamel\n1 grated cheese\n2 zucchini\n1 fake minced meat\n1 tomato sauce\n1 lasagna plates\n1 onion\n1 cream"},
  {"id": "emergency-tortellini", "name": "Emergency tortellini", "time": "quick", "tags": ["pasta"], "ing": "1 veggie tortellini\n1 meat tortellini\n1 cream\n1 tomato sauce\n1 onion"},
  {"id": "qorn-curry", "name": "Qorn curry", "time": "quick", "tags": ["qorn", "curry", "pasta"], "ing": "1 fusilli\n1 Qorn\n1 cream\n1 pineapple"},
  {"id": "red-tagliatelle", "name": "Red tagliatelle", "time": "normal", "tags": ["pasta"]},
  {"id": "green-tagliatelle", "name": "Green tagliatelle", "time": "normal", "tags": ["pasta"]},
  {"id": "qorn-onion-spaetzle", "name": "Qorn with onion sauce and Spätzle", "time": "normal", "tags": ["qorn"]},
  {"id": "veggy-meatballs", "name": "Veggy meatballs", "time": "long", "tags": [], "ing": "1 veggie meatballs\n1 potatoes\n1 cream\n1 milk\n1 broccoli"},
  {"id": "halloumi-pasta", "name": "Halloumi pasta", "time": "quick", "tags": ["pasta", "halloumi"], "ing": "1 cherry tomatoes\n1 cream\n1 spaghetti\n2 halloumi"},
  {"id": "veggy-bolognese", "name": "Veggy bolognese", "time": "normal", "tags": ["pasta"]},
  {"id": "palak-paneer", "name": "Palak paneer", "time": "normal", "tags": ["curry"]},
  {"id": "halloumi-fritters", "name": "Halloumi fritters", "time": "long", "tags": ["halloumi"]},
  {"id": "broccoli-pie", "name": "Broccoli pie", "time": "long", "tags": ["oven"], "ing": "8 eggs\n1 cream\n1 grated cheese\n2 pie dough\n1 broccoli\n2 onions"},
  {"id": "asian-salad", "name": "Asian salad", "time": "normal", "tags": ["salad"]},
  {"id": "mango-curry", "name": "Mango curry", "time": "normal", "tags": ["curry"]},
  {"id": "tacos", "name": "Tacos", "time": "quick", "tags": ["mexican", "beans"]},
  {"id": "black-bean-stew", "name": "Black bean stew", "time": "long", "tags": ["beans", "stew"]},
  {"id": "chili-sin-carne", "name": "Chili sin carne", "time": "long", "tags": ["mexican", "beans"]},
  {"id": "gnocchi", "name": "Zucchini gnocchi", "time": "normal", "tags": ["pasta"], "ing": "1 gnocchi\n1 cream\n1 cherry tomatoes\n2 zucchini\n1 spinach\n1 Philadelphia cheese"},
  {"id": "lentil-stew", "name": "Lentil stew", "time": "long", "tags": ["stew"]},
  {"id": "pumpkin-seed-paste", "name": "Pumpkin seed paste", "time": "quick", "tags": ["pasta"]},
  {"id": "spanish-tortilla", "name": "Spanish tortilla with potatoes", "time": "long", "tags": ["potato", "egg"]},
  {"id": "salmon-pasta", "name": "Salmon pasta", "time": "quick", "tags": ["pasta", "fish"], "ing": "1 salmon\n1 cream\n1 garlic\n1 fusilli"},
  {"id": "chickpea-curry", "name": "Chickpea curry", "time": "normal", "tags": ["curry"]},
  {"id": "thai-red-curry", "name": "Thai red curry", "time": "normal", "tags": ["curry"]},
  {"id": "pumpkin-mascarpone-pasta", "name": "Pumpkin mascarpone pasta", "time": "normal", "tags": ["pasta"], "ing": "2 large Hokkaido pumpkins\n2 mascarpone\n1 fusilli"},
  {"id": "bread", "name": "Bread", "time": "quick", "tags": [], "ing": "1 bread\n1 butter\n1 cherry tomatoes\n1 Gouda\n1 Emmentaler cheese\n1 potato salad\n1 cucumber\n1 hummus"},
  {"id": "bacalhau", "name": "Bacalhau", "time": "long", "tags": ["fish"], "gap": 21},
  {"id": "mushroom-gnocchi", "name": "Mushroom gnocchi", "time": "normal", "tags": ["pasta"], "ing": "1 gnocchi\n1 cream\n1 mushrooms\n1 onion"}
];
