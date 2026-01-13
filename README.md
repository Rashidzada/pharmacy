# 💊 Pharmacy Management System (Offline – Django)

A simple, offline-first **Pharmacy Management System** built with **Django**.  
Designed for small to medium pharmacies to manage **products, batches, purchases, sales, expiry alerts, cashbook, and reports** — without internet dependency.

This project focuses on **clarity, simplicity, and real pharmacy workflow**.

---

## 📌 Key Features

### 🧾 Product & Stock Management
- Add medicines with:
  - Brand name
  - Generic
  - Company
  - Category (Tablet, Syrup, Injection, etc.)
- Multiple batches per product
- Batch-wise expiry date
- Batch-wise stock quantity
- Optional sale price (manual price allowed during sale)
- Low stock alert using reorder level

---

### 📦 Purchase Management
- Supplier-based purchases
- One purchase → multiple products
- Batch creation during purchase
- Supports:
  - No discount
  - One discount
  - Two discounts
  - Discount in percentage or amount
- Purchase return support (normal / short-expiry)
- Automatic stock increase on purchase

---

### 🧑‍⚕️ Sales / POS (Simple & Flexible)
- Walk-in customers supported
- Optional registered customers
- Manual item sale allowed (even if not in inventory)
- Item-level discount
- Bill-level discount
- Tax applied only if defined
- **FIFO selling** (earliest expiry batch sold first)
- Automatic stock deduction on sale

---

### ⏰ Expiry Alert System
- 🔴 Expired items
- 🔴 High risk: ≤ 45 days
- 🟡 Medium risk: ≤ 3 months
- 🟢 Low risk: ≤ 6 months
- Near-expiry and expired stock reports

---

### 📊 Reports
- Daily sales report
- Monthly sales report
- Quantity sold summary
- Top selling products
- Low stock products
- Expiry reports

---

### 💰 Cashbook
- Cash In / Cash Out entries
- Daily cash summary
- Net cash calculation
- Simple, pharmacy-friendly (no complex accounting)

---

## 🖥️ Offline First Design

- Runs **fully offline**
- No internet required
- Works on:
  - Single computer (SQLite)
  - Local network (can be extended later)
- Access via browser:
