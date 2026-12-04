---
date: 2026-12-04
tags:
  - home
aliases:
  - Dashboard
---

# 🧠 VPS (Veille Prevention et Soin)'s Builder Vault

> Claude automatically saves everything important from every conversation.

---

## ⚡ Quick Navigation

[[Boards/Proposals|📋 Proposals]]

📁 Daily · 📁 Projects · 📁 People · 📁 Companies · 📁 Tools · 📁 Dev Logs · 📁 Architecture · 📁 Debugging · 📁 Knowledge · 📁 Tasks · 📁 Ideas

---

## 📅 Recent Daily Notes

```dataview
TABLE WITHOUT ID file.link AS "Day", mood AS "Mood", energy AS "Energy"
FROM "Daily"
SORT date DESC
LIMIT 7
```

---

## 📊 Vault Stats

```dataviewjs
const all = dv.pages("");
dv.paragraph(`📝 **${all.length}** total notes`);
```
