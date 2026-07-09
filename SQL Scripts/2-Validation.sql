-- 2-Validation.sql
-- data quality checks on the bronze layer
-- run each query separately in MySQL Workbench to see the results

USE airbnbprices;


-- 1. how many rows do we have?
SELECT COUNT(*) AS total_raw_rows 
FROM bronze_scraped_listings;


-- 2. check for NULLs or empty values in important columns
SELECT 
    SUM(CASE WHEN property_name IS NULL OR property_name = '' THEN 1 ELSE 0 END) AS missing_name,
    SUM(CASE WHEN city IS NULL OR city = '' THEN 1 ELSE 0 END) AS missing_city,
    SUM(CASE WHEN check_in_date IS NULL OR check_in_date = '' THEN 1 ELSE 0 END) AS missing_date,
    SUM(CASE WHEN scraped_price IS NULL THEN 1 ELSE 0 END) AS missing_price,
    SUM(CASE WHEN room_type IS NULL OR room_type = '' THEN 1 ELSE 0 END) AS missing_room_type,
    SUM(CASE WHEN url IS NULL OR url = '' THEN 1 ELSE 0 END) AS missing_url
FROM bronze_scraped_listings;


-- 3. check if dates can be parsed correctly
SELECT * 
FROM bronze_scraped_listings
WHERE STR_TO_DATE(check_in_date, '%Y-%m-%d') IS NULL;


-- 4. find duplicates (same property + city + date)
-- airbnb shows sponsored listings more than once on the same page
SELECT 
    property_name,
    city,
    check_in_date,
    COUNT(*) AS dup_count
FROM bronze_scraped_listings
GROUP BY property_name, city, check_in_date
HAVING COUNT(*) > 1
ORDER BY dup_count DESC;


-- 5. out of range values

-- price should be positive
SELECT *
FROM bronze_scraped_listings
WHERE scraped_price <= 0;

-- capacity should be positive
SELECT *
FROM bronze_scraped_listings
WHERE person_capacity <= 0;

-- rating should be between 0 and 5
SELECT *
FROM bronze_scraped_listings
WHERE rating_scraped < 0 OR rating_scraped > 5;

-- just a sanity check on reviews
SELECT property_name, city, reviews_count
FROM bronze_scraped_listings
WHERE reviews_count > 50000
ORDER BY reviews_count DESC;


-- 6. check what values exist in categorical columns
SELECT room_type, COUNT(*) AS cnt 
FROM bronze_scraped_listings 
GROUP BY room_type;

-- 6b. explicitly discover 'Unknown' room types (scraper artifacts)
SELECT property_name, city, room_type
FROM bronze_scraped_listings
WHERE room_type = 'Unknown';

SELECT city, COUNT(*) AS cnt 
FROM bronze_scraped_listings 
GROUP BY city;

SELECT day_of_week, COUNT(*) AS cnt 
FROM bronze_scraped_listings 
GROUP BY day_of_week;


-- 7. count per city (we expect around 50 each)
SELECT 
    city, 
    COUNT(*) AS listings_count
FROM bronze_scraped_listings
GROUP BY city
ORDER BY listings_count DESC;
