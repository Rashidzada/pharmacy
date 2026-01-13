
# 💊 Pharmacy Management System (Offline – Django)

An **offline-first Pharmacy Management System** built using **Django**.  
This system is designed for **small to medium pharmacies** to manage daily operations such as:

- Products & stock
- Batch-wise expiry
- Purchases & sales
- FIFO stock handling
- Cashbook
- Reports

👉 **No internet is required after installation.**

---

## 🎯 Project Goals

- Simple & understandable code
- Easy installation
- Practical real-world pharmacy workflow
- Fully offline operation
- Easy to extend in future

---

## 🖥️ System Requirements

### Software
- **Python 3.11 or higher**
- pip (comes with Python)
- Web Browser (Chrome / Edge / Firefox)

### Operating System
- Windows 10 / 11 (Recommended)
- Linux / macOS (also supported)

### Hardware (Minimum)
- 4 GB RAM
- 20 GB free disk space
- Single computer (offline use)

---

## 🛠️ Technology Stack

- Python
- Django
- SQLite (offline database)
- HTML + Bootstrap 5
- No frontend framework
- No internet dependency

---

## 📌 Features

### 🧾 Product & Stock Management
- Brand name, generic, company, category
- Multiple batches per product
- Batch-wise expiry date
- Batch-wise stock quantity
- Optional sale price
- Manual price allowed during sale
- Low stock alert using reorder level

---

### 📦 Purchase Management
- Supplier-based purchases
- Multiple products per purchase
- Multiple discounts (percentage or amount)
- Purchase returns supported
- Automatic stock increase on purchase

---

### 🧑‍⚕️ Sales / POS
- Walk-in customers supported
- Optional registered customers
- Manual item sale (even if product not in stock)
- FIFO (earliest expiry sold first)
- Item-level & bill-level discounts
- Automatic stock deduction

---

### ⏰ Expiry Alert System
- 🔴 Expired items
- 🔴 High risk: ≤ 45 days
- 🟡 Medium risk: ≤ 3 months
- 🟢 Low risk: ≤ 6 months

---

### 📊 Reports
- Daily sales report
- Monthly sales report
- Quantity sold
- Top selling products
- Low stock list
- Expiry reports

---

### 💰 Cashbook
- Cash In / Cash Out
- Daily cash summary
- Net cash calculation
- Simple pharmacy-friendly accounting

---

## 📴 Offline Usage

- Fully works **offline**
- Local SQLite database
- No internet required after setup
- Ideal for **single-computer pharmacy**

---

## 📂 Project Structure

```

pharmacy/
│
├── core/
│   ├── models.py        # Database models
│   ├── views.py         # Business logic
│   ├── forms.py         # Django forms
│   ├── services.py      # FIFO & stock logic
│   ├── urls.py
│   └── templates/
│       └── core/
│           ├── base.html
│           ├── index.html
│           ├── products_list.html
│           ├── product_form.html
│           ├── batches_list.html
│           ├── batch_form.html
│           ├── purchase_list.html
│           ├── purchase_form.html
│           ├── sale_list.html
│           ├── sale_form.html
│           ├── expiry_alerts.html
│           ├── report_daily.html
│           ├── report_monthly.html
│           ├── cash_list.html
│           └── cash_form.html
│
├── pharmacy/
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
│
├── manage.py
├── requirements.txt
└── README.md

````

---

## ⚙️ Installation Process (Step-by-Step)

### 1️⃣ Download / Clone Project
```bash
git clone <your-repository-url>
cd pharmacy
````

OR extract ZIP file and open the project folder.

---

### 2️⃣ Create Virtual Environment

```bash
python -m venv venv
```

Activate it:

**Windows**

```bash
venv\Scripts\activate
```

**Linux / macOS**

```bash
source venv/bin/activate
```

---

### 3️⃣ Install Dependencies

```bash
pip install -r requirements.txt
```

---

### 4️⃣ Apply Database Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

---

### 5️⃣ Create Admin User

```bash
python manage.py createsuperuser
```

Enter username, password, and email.

---

### 6️⃣ Run the System

```bash
python manage.py runserver
```

Open in browser:

* Main System

```
http://127.0.0.1:8000
```

* Admin Panel

```
http://127.0.0.1:8000/admin
```

---

## 🧪 Basic Usage Flow

1. Login to Admin Panel
2. Add:

   * Companies
   * Generics
   * Categories
   * Suppliers
3. Add Products
4. Add Batches or Purchases
5. Start Sales
6. Monitor:

   * Dashboard
   * Expiry alerts
   * Reports
   * Cashbook

---

## 📄 requirements.txt

Create a file named **`requirements.txt`** in the project root:

```txt
Django>=6.0
```

This keeps the project simple and stable.

---

## 🚀 Future Enhancements (Optional)

* Barcode scanning
* Thermal invoice printing (58mm / 80mm)
* Excel import/export
* User roles (Admin / Cashier)
* LAN multi-computer support
* Cloud backup (optional)

---

## 📄 License

This project is intended for:

* Educational use
* Internal pharmacy business use

You are free to modify and extend it.

---

## 🙌 Developer Note

This system is intentionally kept **simple and clean** so that:

* New developers can understand it easily
* Pharmacies can start using it quickly
* Features can be added step-by-step without breaking the system

```

