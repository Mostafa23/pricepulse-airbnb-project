-- 3-Silver_layer.sql
-- clean the bronze data: trim strings, remove duplicates, filter bad rows
-- columns already have correct types from Python (price=INT, rating=FLOAT, etc.)
-- MySQL 8 doesnt allow CREATE TABLE AS WITH CTE, so we use a workaround

USE airbnbprices;

DROP TABLE IF EXISTS silver_scraped_listings;

-- step 1: create the table with all columns + rn for deduplication
-- we keep the highest price when there are duplicates (same property+city+date)
CREATE TABLE silver_scraped_listings AS
SELECT
    ROW_NUMBER() OVER(ORDER BY b.city, b.check_in_date) AS listing_id,

    TRIM(b.property_name) AS property_name,
    LOWER(TRIM(b.city)) AS city,

    CAST(b.check_in_date AS DATE) AS check_in_date,
    TRIM(b.day_of_week) AS day_of_week,

    CAST(b.scraped_price AS DECIMAL(10,2)) AS scraped_price,
    CASE WHEN TRIM(b.room_type) = 'Unknown' THEN 'Entire home/apt' ELSE TRIM(b.room_type) END AS room_type,

    CAST(b.person_capacity AS UNSIGNED) AS person_capacity,
    CAST(b.bedrooms AS UNSIGNED) AS bedrooms,
    CAST(b.beds AS UNSIGNED) AS beds,
    CAST(b.baths AS DECIMAL(4,1)) AS baths,

    CAST(b.has_kitchen AS UNSIGNED) AS has_kitchen,
    CAST(b.has_wifi AS UNSIGNED) AS has_wifi,
    CAST(b.has_ac AS UNSIGNED) AS has_ac,
    CAST(b.has_heating AS UNSIGNED) AS has_heating,
    CAST(b.has_washer AS UNSIGNED) AS has_washer,
    CAST(b.has_pool AS UNSIGNED) AS has_pool,

    NULLIF(CAST(b.cleanliness_rating AS DECIMAL(3,2)), 0) AS cleanliness_rating,
    NULLIF(CAST(b.accuracy_rating AS DECIMAL(3,2)), 0) AS accuracy_rating,
    NULLIF(CAST(b.checkin_rating AS DECIMAL(3,2)), 0) AS checkin_rating,
    NULLIF(CAST(b.communication_rating AS DECIMAL(3,2)), 0) AS communication_rating,
    NULLIF(CAST(b.location_rating AS DECIMAL(3,2)), 0) AS location_rating,
    NULLIF(CAST(b.value_rating AS DECIMAL(3,2)), 0) AS value_rating,

    CAST(b.is_superhost_scraped AS UNSIGNED) AS is_superhost,
    CAST(b.is_guest_favorite AS UNSIGNED) AS is_guest_favorite,
    CAST(b.rating_scraped AS DECIMAL(3,2)) AS rating,
    CAST(b.reviews_count AS UNSIGNED) AS reviews_count,

    TRIM(b.url) AS url,

    ROW_NUMBER() OVER(
        PARTITION BY b.property_name, b.city, b.check_in_date
        ORDER BY b.scraped_price DESC
    ) AS rn

FROM bronze_scraped_listings b
WHERE b.scraped_price > 0;

-- step 2: delete duplicate rows (keep only rn = 1)
DELETE FROM silver_scraped_listings WHERE rn > 1;

-- step 3: drop the rn column, we dont need it anymore
ALTER TABLE silver_scraped_listings DROP COLUMN rn;

-- step 4: re-generate listing_id so its sequential after deletes
-- we need a temp column for this
ALTER TABLE silver_scraped_listings ADD COLUMN new_id INT;

SET @row_num = 0;
UPDATE silver_scraped_listings 
SET new_id = (@row_num := @row_num + 1)
ORDER BY city, check_in_date;

ALTER TABLE silver_scraped_listings DROP COLUMN listing_id;
ALTER TABLE silver_scraped_listings CHANGE new_id listing_id INT NOT NULL;

-- step 5: add primary key
ALTER TABLE silver_scraped_listings
    ADD CONSTRAINT PK_silver_listings PRIMARY KEY (listing_id);

-- check how many rows we ended up with
SELECT COUNT(*) AS total_silver_rows FROM silver_scraped_listings;
