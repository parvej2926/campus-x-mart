const CATEGORY_RULES = [
  ["Books", ["book", "textbook", "notes", "novel", "study", "exam", "course"]],
  ["Electronics", ["laptop", "phone", "charger", "keyboard", "mouse", "headphone", "tablet"]],
  ["Furniture", ["chair", "desk", "table", "bed", "lamp", "shelf", "cabinet"]],
  ["Bikes", ["bike", "cycle", "helmet", "bicycle", "mountain bike"]],
  ["Clothes", ["shirt", "jacket", "jeans", "shoe", "dress", "hoodie", "sneaker"]],
  ["Others", ["misc", "general", "other", "accessory", "tool"]],
];

const TRAINING_EXAMPLES = [
  ["Books", "textbook lecture notes exam study guide novel biology course"],
  ["Books", "used book calculus reading material lab manual"],
  ["Books", "fiction novel school textbook and study notes"],
  ["Electronics", "laptop computer phone charger keyboard mouse tablet"],
  ["Electronics", "headphones smartphone power charger and computer"],
  ["Electronics", "wireless mouse keyboard tablet and laptop"],
  ["Electronics", "desktop computer with a keyboard and mouse"],
  ["Electronics", "portable computer and tablet"],
  ["Furniture", "chair desk table bed lamp shelf cabinet"],
  ["Furniture", "study desk wooden chair and reading lamp"],
  ["Furniture", "bedside table cabinet storage shelf"],
  ["Bikes", "bike bicycle cycle helmet mountain bike"],
  ["Bikes", "used bicycle with a safety helmet"],
  ["Bikes", "mountain bike and cycle accessories"],
  ["Clothes", "shirt jacket jeans shoes dress hoodie sneakers"],
  ["Clothes", "winter jacket and comfortable shoes"],
  ["Clothes", "jeans shirt dress and hoodie"],
  ["Others", "miscellaneous general accessory tool supplies"],
  ["Others", "other household tool and useful accessory"],
  ["Others", "general campus item and small accessories"],
];
const CATEGORIES = CATEGORY_RULES.map(([category]) => category);
const STOP_WORDS = new Set(["a", "an", "and", "campus", "for", "from", "in", "of", "on", "the", "to", "used", "with"]);

function tokenize(value) {
  return String(value || "").toLowerCase().match(/[a-z0-9]+/g) || [];
}

function normalizeText(value) {
  return ` ${tokenize(value).join(" ")} `;
}

const VOCABULARY = Array.from(new Set([
  ...CATEGORY_RULES.flatMap(([, keywords]) => keywords.flatMap(tokenize)),
  ...TRAINING_EXAMPLES.flatMap(([, text]) => tokenize(text)),
])).filter((word) => !STOP_WORDS.has(word)).sort();
const VOCABULARY_INDEX = new Map(VOCABULARY.map((word, index) => [word, index]));
const CATEGORY_INDEX = new Map(CATEGORIES.map((category, index) => [category, index]));

function vectorize(text) {
  const vector = Array(VOCABULARY.length).fill(0);
  for (const token of tokenize(text)) {
    const index = VOCABULARY_INDEX.get(token);
    if (index !== undefined) vector[index] = 1;
  }
  return vector;
}

function matchesKeyword(text, keyword) {
  const escaped = keyword.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  return new RegExp(`\\b${escaped}(?:s|es)?\\b`).test(text);
}

export function suggestCategoryByKeywords(itemText) {
  const text = normalizeText(itemText);
  if (!text.trim()) return null;

  let bestSuggestion = null;
  for (const [category, keywords] of CATEGORY_RULES) {
    const matchedKeywords = keywords.filter((keyword) => matchesKeyword(text, keyword));
    if (matchedKeywords.length > (bestSuggestion?.matchedKeywords.length || 0)) {
      bestSuggestion = { category, matchedKeywords, source: "keyword-fallback" };
    }
  }

  return bestSuggestion;
}

let modelPromise;

async function loadModel() {
  if (!modelPromise) {
    modelPromise = (async () => {
      const tf = await import("@tensorflow/tfjs");
      await tf.ready();
      const model = tf.sequential();
      model.add(tf.layers.dense({
        inputShape: [VOCABULARY.length],
        units: CATEGORIES.length,
        activation: "softmax",
      }));
      model.compile({ optimizer: tf.train.adam(0.06), loss: "categoricalCrossentropy" });

      const inputs = tf.tensor2d(TRAINING_EXAMPLES.map(([, text]) => vectorize(text)));
      const labels = tf.tensor2d(TRAINING_EXAMPLES.map(([category]) => {
        const label = Array(CATEGORIES.length).fill(0);
        label[CATEGORY_INDEX.get(category)] = 1;
        return label;
      }));

      try {
        await model.fit(inputs, labels, {
          epochs: 140,
          batchSize: 6,
          shuffle: true,
          verbose: 0,
        });
      } catch (error) {
        model.dispose();
        throw error;
      } finally {
        inputs.dispose();
        labels.dispose();
      }

      return { tf, model };
    })().catch((error) => {
      modelPromise = undefined;
      throw error;
    });
  }

  return modelPromise;
}

export async function suggestCategory(itemText) {
  const text = normalizeText(itemText);
  if (!text.trim()) return null;

  const keywordSuggestion = suggestCategoryByKeywords(itemText);
  const vector = vectorize(itemText);
  if (!vector.some(Boolean)) return keywordSuggestion;

  const { tf, model } = await loadModel();
  const input = tf.tensor2d([vector]);
  const output = model.predict(input);
  const prediction = Array.isArray(output) ? output[0] : output;

  try {
    const probabilities = await prediction.data();
    let bestIndex = 0;
    for (let index = 1; index < probabilities.length; index += 1) {
      if (probabilities[index] > probabilities[bestIndex]) bestIndex = index;
    }

    const confidence = probabilities[bestIndex];
    if (confidence < 0.55) return keywordSuggestion;

    const category = CATEGORIES[bestIndex];
    const matchedKeywords = CATEGORY_RULES.find(([name]) => name === category)[1]
      .filter((keyword) => matchesKeyword(text, keyword));
    return { category, matchedKeywords, confidence, source: "tensorflow-js" };
  } finally {
    input.dispose();
    prediction.dispose();
  }
}
