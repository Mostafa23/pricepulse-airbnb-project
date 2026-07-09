# 🌍 European Airbnb Data Engineering Project

<div align="center">
  
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-005C84?style=for-the-badge&logo=mysql&logoColor=white)
![Power BI](https://img.shields.io/badge/PowerBI-F2C811?style=for-the-badge&logo=Power%20BI&logoColor=white)
![Selenium](https://img.shields.io/badge/Selenium-43B02A?style=for-the-badge&logo=Selenium&logoColor=white)

</div>

## 👋 Hello!
Welcome to my Data Engineering and Analysis portfolio project! 
I wanted to build a complete data pipeline from scratch to challenge myself and put everything I've learned into practice. I decided to scrape real Airbnb data from 10 different European cities, clean it up, build a database, and make a cool Power BI dashboard.

It was a lot of hard work, but I'm really proud of how the final dashboards turned out!

---

## 📊 My Power BI Dashboards

### 1️⃣ Market Overview
Here I wanted to see the big picture. How much does an Airbnb cost? Where are they located? 
I made some KPIs for the Average Price and Total Listings, and added a map so you can see where the properties are. I also noticed that Saturdays are usually the most expensive days to book!

<div align="center">
  <img src="images/page1.png" alt="Market Overview Dashboard" width="800"/>
</div>

### 2️⃣ Quality & Reviews Analysis
On this page, I dug into the ratings. I wanted to see who the Superhosts are and what their ratings look like.
I built a nice table with clickable URLs so you can actually visit the top-rated properties. I also made a chart comparing cleanliness, location, and accuracy ratings.

<div align="center">
  <img src="images/page2.png" alt="Quality & Reviews Dashboard" width="800"/>
</div>

---

## 🏗️ How I Built This (The Pipeline)

I wanted to follow the **Medallion Architecture** (Bronze, Silver, Gold) because that's what the pros use. Here is how my pipeline works:

```mermaid
graph LR
    A[Airbnb Website] -->|My Python Scraper| B(Raw CSV)
    B -->|Pandas| C[(MySQL Bronze Layer)]
    C -->|SQL Cleaning| D[(MySQL Silver Layer)]
    D -->|Star Schema| E[(MySQL Gold Layer)]
    E -->|Import| F[Power BI]
```

### 1️⃣ Getting the Data (Python & Selenium)
I wrote a web scraper using `Selenium` to go to Airbnb, search for 10 cities, and extract prices, ratings, and amenities. Dealing with dynamic web pages was tricky, but I got it working!

### 2️⃣ Cleaning the Data (MySQL)
I loaded the raw data into MySQL (Bronze layer). Then, I wrote SQL scripts to clean it up (Silver layer). I had to handle duplicates using `ROW_NUMBER()`, and I converted empty ratings into `NULL` so they wouldn't mess up my Power BI averages.

### 3️⃣ The Gold Layer (Star Schema)
To make Power BI run smoothly, I designed a **Star Schema**. I split my cleaned data into:
- `gold_dim_property`: All the details about the house (city, wifi, pool, etc.)
- `gold_dim_date`: For time analysis.
- `gold_fact_pricing`: Just the financial stuff (price).
- `gold_fact_reviews`: Just the quality stuff (ratings, superhost status).
I also transformed 0s and 1s into "Yes" and "No" in SQL so I wouldn't have to write long DAX formulas later!

---

## 🛠️ Try It Yourself!

I wrote a python script that runs the whole process automatically. If you want to test my code:

1. Clone my repo.
2. Put your MySQL passwords in a `.env` file (see `.env.example`).
3. Run my pipeline script:
   ```bash
   python run_pipeline.py
   ```
   *(Add `--scrape` if you want it to actually open a browser and scrape fresh data!)*
4. Open the Power BI file and click Refresh!

---

## 💡 What I Learned
Through this project, I really improved my skills in:
- Writing solid **Python** scripts and using **Selenium**.
- Building an **ETL pipeline** and dealing with dirty real-world data.
- Writing advanced **SQL** (CTEs, Window Functions, Data Type casting).
- Designing a **Star Schema** for a Data Warehouse.
- Creating clean, professional, and interactive **Power BI Dashboards**.

Thanks for checking out my project! Feel free to reach out if you have any questions.

## 📝 License
This project is open-source and available under the **MIT License**. Feel free to use it, modify it, and learn from it!

---
*Created by Mostafa Abdallah Mohamed Abdallah*
