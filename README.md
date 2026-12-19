# Ostad Data Engineering Bootcamp — Batch 01

এই repo-তে কোর্সের সব data, starter কোড আর ল্যাবের সমাধান থাকবে। প্রতি সপ্তাহে
নতুন ফোল্ডার যোগ হবে।

**ইন্সট্রাক্টর:** সাদাত হাসান · **ব্যাচ শুরু:** ২৮ অক্টোবর ২০২৬

---

## প্রথমবার যা করবেন

সেটআপ গাইডটা ধরে ধরে করুন (লিংক ক্লাসের গ্রুপে আছে)। সংক্ষেপে:

```bash
# 1. repo-টা নিজের মেশিনে নামান (ZIP না — clone)
mkdir -p ~/de-bootcamp && cd ~/de-bootcamp
git clone https://github.com/sadathasan4/ostad-de-bootcamp.git
cd ostad-de-bootcamp

# 2. সব বসিয়ে নিন (Python, pip, venv, git + .venv তৈরি)
bash setup/setup.sh

# 3. সব ঠিক আছে কি না দেখুন
python3 setup/doctor.py
```

প্রতি সপ্তাহে নতুন ফাইল আনতে শুধু:

```bash
cd ~/de-bootcamp/ostad-de-bootcamp
git pull
```

> ZIP নামিয়ে খুললে ফোল্ডারের নাম হয় `ostad-de-bootcamp-main`, আর ওখানে
> `git pull` চলে না। তাই clone করাই ভালো।

শেষের `SUMMARY:` লাইনটা কপি করে ক্লাসের চ্যাটে পাঠাবেন।

পরের বার টার্মিনাল খুললে প্রজেক্টের পরিবেশ চালু করতে ভুলবেন না:

```bash
source .venv/bin/activate
```

---

## ফোল্ডারগুলো

```
setup/              সেটআপ স্ক্রিপ্ট আর পরীক্ষার টুল
  setup.sh          এক কমান্ডে সব বসায়
  doctor.py         কী ঠিক আছে, কী নেই — বলে দেয়

module-01/          সপ্তাহ ১ — Getting Started
  data/             ল্যাবের data ফাইল
  starter/          যে ফাইলগুলো আপনি পূরণ করবেন
  solution/         ক্লাসের পরে মেলানোর জন্য
  assignments/      ক্লাসের পরের কাজ

module-02/          সপ্তাহ ২ — Git, GitHub, Python-এর শুরু
  data/             ল্যাবের কাঁচা ফাইল
  starter/          যে ফাইলগুলো আপনি পূরণ করবেন
  solution/         ক্লাসের পরে মেলানোর জন্য
  templates/        নিজের repo-তে বসানোর নমুনা
  assignments/      ক্লাসের পরের কাজ
  GIT_CHEATSHEET.md

module-03/          সপ্তাহ ৩ — Python Core II ও III: if, loop, list, function, module
  starter/          যে ফাইলগুলো আপনি পূরণ করবেন
  solution/         ক্লাসের পরে মেলানোর জন্য
  assignments/      মডিউলের শেষের কাজ

module-04/          সপ্তাহ ৪ — dictionary, CSV আর JSON
  starter/          যে ফাইলগুলো আপনি পূরণ করবেন
  solution/         ক্লাসের পরে মেলানোর জন্য
  assignments/      মডিউলের শেষের কাজ

module-05/          সপ্তাহ ৫ — ভাঙা data: exception, logging, retry
  data/             নোংরা CSV — ২০ সারি, ৬টা ভাঙা
  starter/          যে ফাইলগুলো আপনি পূরণ করবেন
  solution/         সমাধান আর নমুনা log

module-07/          সপ্তাহ ৭ — pandas
  data/             ৫০,০০০ অর্ডারের এক বছরের ডেটা + products.json
  notebooks/        Colab notebook — ল্যাব আর সমাধান

module-06/          সপ্তাহ ৬ — venv, pip, .env, config, argparse
  RUN_SHEET.md      ক্লাসে চালানোর কমান্ডগুলো
  requirements.txt  pinned dependency
  config.yaml       default setting
  .env.example      কোন কোন secret লাগে (value কখনো না)
  starter/          যে ফাইলগুলো আপনি পূরণ করবেন
  solution/         সমাধান
  assignments/      মডিউলের শেষের কাজ
```

> মডিউল ৬ থেকে লিখিত ফাইলগুলো ইংরেজিতে — আপনারাই চেয়েছিলেন। ক্লাস আগের
> মতোই বাংলায়।

---

## ThelaGari (ঠেলাগাড়ি) — আমাদের কাল্পনিক কোম্পানি

পুরো কোর্সে আমরা একটাই কোম্পানির data নিয়ে কাজ করবো — **ThelaGari**, ঢাকাভিত্তিক
একটা অনলাইন গ্রোসারি ডেলিভারি সার্ভিস (সম্পূর্ণ কাল্পনিক, কোনো বাস্তব কোম্পানির
সাথে মিল নেই)।

সপ্তাহে সপ্তাহে data-টা বড় হবে, আর আপনি নতুন নতুন জিনিস দিয়ে সেটা সামলাবেন:

| সপ্তাহ | ThelaGari-র কোন অংশটা |
|---|---|
| ১–৬ | orders-এর CSV ফাইল, server-এর log |
| ৭–৮ | ওদের API, আর ওয়েবসাইট থেকে তোলা দাম |
| ৯–১৩ | পুরো অর্ডার ডেটাবেস — PostgreSQL-এ |
| ১৪–১৭ | warehouse, star schema, রোজকার pipeline |
| ১৮–২১ | Docker, Airflow, dbt দিয়ে সব স্বয়ংক্রিয় |
| ২২–২৪ | data lake, Spark, Kafka, আর ক্যাপস্টোন |

একটা ডোমেইন একবার বুঝে নিলে পরে আর ডোমেইন বোঝায় সময় যায় না — পুরো মনোযোগটা
টেকনিক্যাল জিনিসে দেওয়া যায়।

---

## নিয়ম

- ল্যাব নিজে করার চেষ্টা করুন, তারপর `solution/` দেখুন। আগে দেখলে শেখাটা হয় না।
- আটকে গেলে প্রশ্ন করার সময় শুধু "কাজ করছে না" লিখবেন না — কী করেছেন, কী error
  এসেছে, সেটা লিখবেন। এই অভ্যাসটা চাকরিতেও কাজে দেবে।
- `data/` ফোল্ডারের ফাইল বদলাবেন না। নিজের আউটপুট নিজের ফোল্ডারে রাখুন।
