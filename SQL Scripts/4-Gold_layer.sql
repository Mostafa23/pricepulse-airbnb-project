-- 4-Gold_layer.sql
-- -----------------------------------------------------------------------------
-- PROFESSIONAL KIMBALL STAR SCHEMA FOR AIRBNB DATA WAREHOUSE
-- -----------------------------------------------------------------------------
-- This script creates a read-optimized Star Schema for Power BI / Tableau.
-- We transform 0/1 boolean columns into expressive "Yes"/"No" strings to 
-- avoid DAX formatting overhead. 
-- We also split the Facts into two tables by Business Process: 
-- 1. gold_fact_pricing (Focuses on monetary values)
-- 2. gold_fact_reviews (Focuses on quality and host status)
-- -----------------------------------------------------------------------------

USE airbnbprices;

-- Drop tables in the correct order to respect foreign key constraints
DROP TABLE IF EXISTS gold_fact_pricing;
DROP TABLE IF EXISTS gold_fact_reviews;
DROP TABLE IF EXISTS gold_dim_date;
DROP TABLE IF EXISTS gold_dim_property;


-- -----------------------------------------------------------------------------
-- 1. DIMENSION: gold_dim_date
-- -----------------------------------------------------------------------------
CREATE TABLE gold_dim_date (
    date_key    INT NOT NULL PRIMARY KEY,
    full_date   DATE NOT NULL,
    `year`      INT,
    `quarter`   INT,
    `month`     INT,
    month_name  VARCHAR(20),
    `day`       INT,
    day_name    VARCHAR(20),
    is_weekend  VARCHAR(5) -- Transformed to Yes/No
);

INSERT INTO gold_dim_date
SELECT DISTINCT
    CAST(DATE_FORMAT(check_in_date, '%Y%m%d') AS UNSIGNED) AS date_key,
    check_in_date AS full_date,
    YEAR(check_in_date) AS `year`,
    QUARTER(check_in_date) AS `quarter`,
    MONTH(check_in_date) AS `month`,
    MONTHNAME(check_in_date) AS month_name,
    DAY(check_in_date) AS `day`,
    DAYNAME(check_in_date) AS day_name,
    CASE WHEN DAYOFWEEK(check_in_date) IN (1, 7) THEN 'Yes' ELSE 'No' END AS is_weekend
FROM silver_scraped_listings;


-- -----------------------------------------------------------------------------
-- 2. DIMENSION: gold_dim_property
-- -----------------------------------------------------------------------------
-- Generates unique properties (property_name + city) and formats boolean amenities

CREATE TABLE gold_dim_property AS
SELECT
    ROW_NUMBER() OVER(ORDER BY sub.city, sub.property_name) AS property_id,
    sub.property_name,
    sub.city,
    sub.room_type,
    sub.person_capacity,
    sub.bedrooms,
    sub.beds,
    sub.baths,
    
    -- Expressive Values for Amenities
    CASE WHEN sub.has_kitchen = 1 THEN 'Yes' ELSE 'No' END AS has_kitchen,
    CASE WHEN sub.has_wifi = 1 THEN 'Yes' ELSE 'No' END AS has_wifi,
    CASE WHEN sub.has_ac = 1 THEN 'Yes' ELSE 'No' END AS has_ac,
    CASE WHEN sub.has_heating = 1 THEN 'Yes' ELSE 'No' END AS has_heating,
    CASE WHEN sub.has_washer = 1 THEN 'Yes' ELSE 'No' END AS has_washer,
    CASE WHEN sub.has_pool = 1 THEN 'Yes' ELSE 'No' END AS has_pool,
    
    sub.url
FROM (
    SELECT 
        property_name, city, room_type, person_capacity, 
        bedrooms, beds, baths,
        has_kitchen, has_wifi, has_ac, has_heating, has_washer, has_pool, url,
        ROW_NUMBER() OVER(PARTITION BY property_name, city ORDER BY listing_id) AS rn
    FROM silver_scraped_listings
) sub
WHERE sub.rn = 1;

-- Add primary key
ALTER TABLE gold_dim_property MODIFY property_id INT NOT NULL;
ALTER TABLE gold_dim_property ADD CONSTRAINT PK_gold_property PRIMARY KEY (property_id);


-- -----------------------------------------------------------------------------
-- 3. FACT: gold_fact_pricing
-- -----------------------------------------------------------------------------
-- Contains only pricing and capacity metrics for financial analysis.

CREATE TABLE gold_fact_pricing AS
SELECT 
    sl.listing_id AS fact_id,
    dp.property_id,
    CAST(DATE_FORMAT(sl.check_in_date, '%Y%m%d') AS UNSIGNED) AS date_key,
    sl.scraped_price AS price
FROM silver_scraped_listings sl
JOIN gold_dim_property dp 
    ON sl.property_name = dp.property_name 
    AND sl.city = dp.city;

ALTER TABLE gold_fact_pricing MODIFY fact_id INT NOT NULL;
ALTER TABLE gold_fact_pricing ADD CONSTRAINT PK_gold_pricing PRIMARY KEY (fact_id);
ALTER TABLE gold_fact_pricing MODIFY date_key INT NOT NULL;
ALTER TABLE gold_fact_pricing ADD CONSTRAINT FK_fact_pricing_date FOREIGN KEY (date_key) REFERENCES gold_dim_date(date_key);
ALTER TABLE gold_fact_pricing ADD CONSTRAINT FK_fact_pricing_property FOREIGN KEY (property_id) REFERENCES gold_dim_property(property_id);
CREATE INDEX IX_fact_pricing_date ON gold_fact_pricing(date_key);
CREATE INDEX IX_fact_pricing_property ON gold_fact_pricing(property_id);


-- -----------------------------------------------------------------------------
-- 4. FACT: gold_fact_reviews
-- -----------------------------------------------------------------------------
-- Contains granular ratings and host status metrics for quality analysis.

CREATE TABLE gold_fact_reviews AS
SELECT 
    sl.listing_id AS fact_id,
    dp.property_id,
    CAST(DATE_FORMAT(sl.check_in_date, '%Y%m%d') AS UNSIGNED) AS date_key,
    
    sl.rating AS rating_overall,
    sl.reviews_count,
    sl.cleanliness_rating,
    sl.accuracy_rating,
    sl.checkin_rating,
    sl.communication_rating,
    sl.location_rating,
    sl.value_rating,
    
    -- Expressive Values for Host Status
    CASE WHEN sl.is_superhost = 1 THEN 'Superhost' ELSE 'Regular' END AS host_status,
    CASE WHEN sl.is_guest_favorite = 1 THEN 'Favorite' ELSE 'Normal' END AS guest_favorite_status

FROM silver_scraped_listings sl
JOIN gold_dim_property dp 
    ON sl.property_name = dp.property_name 
    AND sl.city = dp.city;

ALTER TABLE gold_fact_reviews MODIFY fact_id INT NOT NULL;
ALTER TABLE gold_fact_reviews ADD CONSTRAINT PK_gold_reviews PRIMARY KEY (fact_id);
ALTER TABLE gold_fact_reviews MODIFY date_key INT NOT NULL;
ALTER TABLE gold_fact_reviews ADD CONSTRAINT FK_fact_reviews_date FOREIGN KEY (date_key) REFERENCES gold_dim_date(date_key);
ALTER TABLE gold_fact_reviews ADD CONSTRAINT FK_fact_reviews_property FOREIGN KEY (property_id) REFERENCES gold_dim_property(property_id);
CREATE INDEX IX_fact_reviews_date ON gold_fact_reviews(date_key);
CREATE INDEX IX_fact_reviews_property ON gold_fact_reviews(property_id);


-- -----------------------------------------------------------------------------
-- VERIFICATION QUERY
-- -----------------------------------------------------------------------------
SELECT 'gold_dim_date' AS table_name, COUNT(*) AS row_count FROM gold_dim_date
UNION ALL
SELECT 'gold_dim_property', COUNT(*) FROM gold_dim_property
UNION ALL
SELECT 'gold_fact_pricing', COUNT(*) FROM gold_fact_pricing
UNION ALL
SELECT 'gold_fact_reviews', COUNT(*) FROM gold_fact_reviews;
