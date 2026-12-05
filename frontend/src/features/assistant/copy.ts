/** Copy for the assistant feature (Guidelines §9): Ghina reviews wording here without touching logic. */
const en = {
  noAnswerText: "No answer was generated.",
  degradedReason: "Reason",
  citations: "Citations",
  passages: "Retrieved passages (verbatim)",
  checks: "Grounding checks",
  assistantTitle: "Regulation assistant",
  askPlaceholder: "Ask about university regulations (do not include personal data)…",
  ask: "Ask",
  llmDown: "The AI service is currently unavailable. Answers will show matching regulation passages only.",
  assistantEnOnly: "The assistant answers in English only (per the API contract).",
  assistantLongWait: "Searching approved sources… this can take up to 30 seconds.",
  assistantEmpty: "Ask a question to get an answer based only on published regulations.",
};

const ar: typeof en = {
  noAnswerText: "لم يتم توليد إجابة.",
  degradedReason: "السبب",
  citations: "الاستشهادات",
  passages: "مقاطع مسترجعة (حرفية)",
  checks: "فحوصات التوثيق",
  assistantTitle: "مساعد اللوائح",
  askPlaceholder: "اسأل عن لوائح الجامعة (بدون بيانات شخصية)…",
  ask: "اسأل",
  llmDown: "خدمة الذكاء الاصطناعي غير متاحة حاليًا. ستعرض الإجابات مقاطع اللوائح المطابقة فقط.",
  assistantEnOnly: "المساعد يجيب بالإنجليزية فقط حسب عقد الـ API — اكتب سؤالك بالإنجليزية.",
  assistantLongWait: "جارٍ البحث في المصادر المعتمدة… قد يستغرق ذلك حتى 30 ثانية.",
  assistantEmpty: "اطرح سؤالًا لتحصل على إجابة مبنية فقط على اللوائح المنشورة.",
};

export const copy = { en, ar };
