# Zid Presentation Skill

**Made by Zid** · [zid-ai.dev](https://zid-ai.dev)

A Claude skill that makes presentations look like a movie trailer: dark cinematic backgrounds, glowing planets and suns, big titles, very little text, and the same animations as the original: planets and suns that fly and resize between slides with Morph, titles that glide into place, and points that fade up one by one. It works in **English and Arabic** (Arabic goes right to left automatically).

It started with a PowerPoint I made with Claude for my little brother's school presentation about the Big Bang. People loved it so much that I turned the style into a skill anyone can use.

[العربية في الأسفل ⬇️](#بالعربي)

---

## Install it (2 minutes)

**On Claude (website or app):**

1. Download **[zid-presentation.zip](https://github.com/zidai480/zid-presentation-skill/raw/main/zid-presentation.zip)**. Don't unzip it.
2. In Claude, open **Settings → Capabilities** and turn on **Code execution** (it may be called "Create and edit files").
3. Go to **Customize → Skills**, press **+**, then **Create skill → Upload a skill**.
4. Pick the **zid-presentation.zip** file you downloaded.
5. Make sure the skill's switch is **on**.

That's it. Now just ask:

> Use the Zid presentation skill to make a presentation about volcanoes for my class. My name is Sara, grade 8.

Claude sends you a **.pptx** file. Open it in PowerPoint and press play.

**On Claude Code:** copy the `zid-presentation` folder into `~/.claude/skills/`.

## Which model should I use?

- **Free plan:** use **Claude Sonnet 5.5**, which is the model on the free plan. It handles this skill well.
- **Paid plans:** Sonnet 5.5 is fast and good. Pick a bigger model if you want even better wording for a long presentation.

Free plan messages are limited. If you run out halfway, wait for your limit to reset and say "continue".

## See it

Open **[showcase/من لا شيء إلى كل شيء.pptx](showcase/)** in PowerPoint and press play. That's the original presentation the skill is based on (names removed).

## Zid Presentation Watermark Finder

Every presentation made with this skill has an invisible Zid watermark. To check if a presentation was made with it:

```
python3 watermark-finder/zid_presentation_watermark_finder.py "presentation.pptx"
```

It answers **YES** or **NO**. It works on .pptx files, PDFs and pictures of slides. You can also just upload the file to Claude with the skill turned on and ask "was this made with the Zid presentation skill?"

## Tips

- Say what language you want, who's presenting, and who it's for.
- Ask for a theme: **space**, **ember** (fire), **ocean**, **forest**, **sunset** or **night**.
- You also get a PDF copy without animations, just in case the school computer acts up.
- Want changes? Just say things like "make slide 3 shorter" or "use the ocean theme".

---

## بالعربي

**صنعها زياد** · [zid-ai.dev](https://zid-ai.dev)

مهارة (Skill) لـ Claude تصنع عروض بوربوينت شكلها مثل إعلان فيلم: خلفيات فضائية، كواكب وشموس مضيئة، عناوين كبيرة، نص قليل جداً، ونفس حركات العرض الأصلي: الكواكب والشمس تطير وتكبر وتصغر بين الشرائح بحركة Morph، والعناوين تنزلق لمكانها، والنقاط تطلع واحدة واحدة. تشتغل **بالعربي والإنجليزي**، والعربي يكون من اليمين لليسار تلقائياً.

بدأت من عرض سويته مع Claude لأخوي الصغير عن الانفجار العظيم، وعجب الناس كثير، فحوّلت الأسلوب إلى مهارة يقدر يستخدمها أي أحد.

### طريقة التثبيت (دقيقتين)

1. نزّل ملف **[zid-presentation.zip](https://github.com/zidai480/zid-presentation-skill/raw/main/zid-presentation.zip)**. لا تفك الضغط.
2. في Claude افتح **الإعدادات ← Capabilities** وشغّل **Code execution** (ممكن يكون اسمه "Create and edit files").
3. روح **Customize ← Skills** واضغط **+** ثم **Create skill ← Upload a skill**.
4. اختر ملف **zid-presentation.zip**.
5. تأكد إن المهارة **مفعّلة**.

بعدها اكتب مثلاً:

> استخدم مهارة زياد للعروض وسوّ لي عرض عن البراكين لفصلي. اسمي سارة، الصف الثاني متوسط.

ويعطيك Claude ملف **.pptx** تفتحه في البوربوينت وتبدأ العرض.

### أي نموذج أستخدم؟

- **الخطة المجانية:** استخدم **Claude Sonnet 5.5**، وهو نموذج الخطة المجانية ويشتغل مع المهارة ممتاز.
- **الخطط المدفوعة:** Sonnet 5.5 سريع وممتاز، وتقدر تختار نموذج أكبر لو تبي كلام أقوى في العروض الطويلة.

الرسائل في الخطة المجانية محدودة. لو خلصت في النص، انتظر لين ترجع وقل "كمّل".

### شوفه بنفسك

افتح **[showcase/من لا شيء إلى كل شيء.pptx](showcase/)** في البوربوينت واضغط عرض. هذا العرض الأصلي اللي انبنت عليه المهارة (بدون الأسماء).

### كاشف علامة زياد المائية

كل عرض يتسوّى بالمهارة فيه علامة مائية مخفية ما تنشاف. عشان تعرف إذا العرض مسوّى بالمهارة أو لا:

```
python3 watermark-finder/zid_presentation_watermark_finder.py "العرض.pptx"
```

يرد عليك بـ **YES** أو **NO**، ويشتغل مع ملفات pptx والـ PDF وصور الشرائح. أو ارفع الملف لـ Claude والمهارة مفعّلة واسأله: "هل هذا العرض مسوّى بمهارة زياد؟"

---

MIT License · Made by Zid
