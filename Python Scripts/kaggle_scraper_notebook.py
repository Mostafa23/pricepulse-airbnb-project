!wget -q https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
!apt-get install -y ./google-chrome-stable_current_amd64.deb
!pip install selenium webdriver-manager pandas

import time
import random
import re
import os
import pandas as pd
import concurrent.futures
from datetime import datetime, timedelta
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager

def get_details_and_fav(driver, wait):
    rating, reviews, is_fav = 0, "0", 0 
    try:
        try:
            review_link = wait.until(EC.presence_of_element_located(
                (By.XPATH, "//a[contains(@href, 'reviews')] | //button[contains(., 'reviews')] | //a[contains(@href, 'comment')] | //button[contains(., 'comment')]")
            ))
        except:
            try:
                h1_parent = driver.find_element(By.TAG_NAME, "h1").find_element(By.XPATH, "./..").text
                if "New" in h1_parent or "Nouveau" in h1_parent or "Nuevo" in h1_parent or "Neu" in h1_parent: return 0, "0", 0
            except: pass
            return rating, reviews, is_fav

        link_text = review_link.get_attribute("textContent").strip()
        clean_link = " ".join(link_text.split())
        
        parent_text = review_link.find_element(By.XPATH, "./..").get_attribute("textContent").strip()
        clean_parent = " ".join(parent_text.split())

        if "Guest favorite" in clean_link or "Guest favorite" in clean_parent or "Coup de cœur" in clean_parent:
            is_fav = 1
            r_match = re.search(r"(\d[.,]\d{1,2})", clean_parent)
            if r_match: rating = r_match.group(1).replace(',', '.')
            rev_match = re.search(r"(\d+)\s*(Review|commentaire|bewertung|reseña)", clean_parent, re.IGNORECASE)
            if rev_match: reviews = rev_match.group(1)
        else:
            is_fav = 0
            if "New" in clean_parent or "Nouveau" in clean_parent:
                rating = 0
            else:
                r_match = re.search(r"(\d[.,]\d{1,2})", clean_parent)
                if r_match: rating = r_match.group(1).replace(',', '.')

            rev_match = re.search(r"(\d+)\s*(review|commentaire|bewertung|reseña)", clean_link, re.IGNORECASE)
            if not rev_match:
                rev_match = re.search(r"(\d+)\s*(review|commentaire|bewertung|reseña)", clean_parent, re.IGNORECASE)
            if rev_match: reviews = rev_match.group(1)
    except: pass
    return rating, reviews, is_fav

def create_driver():
    chrome_options = Options()
    chrome_options.add_argument("--headless=new") 
    chrome_options.add_argument("--no-sandbox") 
    chrome_options.add_argument("--disable-dev-shm-usage") 
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    # CRITICAL: Force English language so regex works perfectly!
    chrome_options.add_argument("--lang=en-US")
    
    chrome_options.page_load_strategy = 'eager' 
    prefs = {
        "profile.managed_default_content_settings.images": 2,
        "intl.accept_languages": "en,en_US"
    }
    chrome_options.add_experimental_option("prefs", prefs)
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=chrome_options)

def extract_number(pattern, text, default=0):
    match = re.search(pattern, text, re.IGNORECASE)
    if match: return int(match.group(1))
    return default

def extract_amenity(pattern, text):
    return 1 if re.search(pattern, text, re.IGNORECASE) else 0

def extract_rating(keyword, text):
    pattern = rf'({keyword})[^\d]*(\d[.,]\d)|(\d[.,]\d)[^\d]*({keyword})'
    match = re.search(pattern, text, re.IGNORECASE)
    if match:
        val = match.group(2) if match.group(2) else match.group(3)
        if val:
            return float(val.replace(',', '.'))
    return 0.0

def scrape_city(city, date_list):
    driver = create_driver()
    city_data = []
    total_target = 50 # We want exactly 50 per city
    total_scraped_city = 0
    day_count = 0
    
    try:
        for d in date_list:
            day_count += 1
            
            # Simple math to reach 50 properties over 14 days perfectly:
            # 4 properties * 8 days = 32 properties
            # 3 properties * 6 days = 18 properties
            # Total = 50 properties exactly!
            target_count = 4 if day_count <= 8 else 3
            items_scraped = 0 
            scraped_ids_this_day = set()
            page_offset = 0
            retry_count = 0
            
            check_in = d.strftime('%Y-%m-%d')
            check_out = (d + timedelta(days=1)).strftime('%Y-%m-%d')
            day_of_week = d.strftime('%A')
            
            base_url = f"https://www.airbnb.com/s/{city}/homes?refinement_paths%5B%5D=%2Fhomes&date_picker_type=calendar&search_type=filter_change&min_bedrooms=2&room_types%5B%5D=Entire%20home%2Fapt&check_in={check_in}&check_out={check_out}"
            
            items_scraped = 0 
            page_offset = 0
            retry_count = 0
            
            while items_scraped < target_count:
                if page_offset > 180: # Max 10 pages, if still not reached 10, skip to next day
                    print(f"[{city.upper()} - Day {day_count}/14] Reached max page offset. Skipping rest of day.")
                    break
                    
                paginated_url = base_url if page_offset == 0 else base_url + f"&items_offset={page_offset}"
                driver.get(paginated_url)
                wait = WebDriverWait(driver, 15)
                
                try:
                    wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, "div[data-testid='card-container']")))
                except: pass

                listings = driver.find_elements(By.CSS_SELECTOR, "div[data-testid='card-container']")
                
                if len(listings) == 0:
                    if retry_count < 3:
                        print(f"[{city.upper()} - Day {day_count}/14] Anti-Bot detected or no listings! Waiting 15s...")
                        time.sleep(15)
                        retry_count += 1
                        continue
                    else:
                        print(f"[{city.upper()} - Day {day_count}/14] Skipping day due to persistent block.")
                        break

                listing_urls = []
                for l in listings:
                    try:
                        url = l.find_element(By.TAG_NAME, "a").get_attribute("href")
                        listing_urls.append(url)
                    except: continue

                if not listing_urls:
                    break

                items_before_page = items_scraped
                for url in listing_urls:
                    if items_scraped >= target_count: break
                    
                    try:
                        driver.set_page_load_timeout(20)
                        driver.get(url)
                        wait.until(EC.presence_of_element_located((By.TAG_NAME, "h1")))
                        
                        try: name = driver.find_element(By.TAG_NAME, "h1").text
                        except: name = "No Title"

                        is_superhost = 0
                        try:
                            driver.execute_script("window.scrollBy(0, 500);")
                            time.sleep(0.1)  
                            body_text = driver.find_element(By.TAG_NAME, "body").text
                            
                            if "Superhost" in body_text or "Superhôte" in body_text: is_superhost = 1
                        except: pass

                        rating, reviews, is_fav = get_details_and_fav(driver, wait)

                        person_capacity = 0
                        bedrooms = 0
                        beds = 0
                        baths = 0
                        room_type = "Unknown"
                        
                        try:
                            person_capacity = extract_number(r'(\d+)\s*(guests?|voyageurs?|hospedes|ospiti|huéspedes|gäste)', body_text)
                            beds = extract_number(r'(\d+)\s*(beds?|lits?|camas?|letti|betten)', body_text)
                            bedrooms = extract_number(r'(\d+)\s*(bedrooms?|chambres?|quartos?|camere|habitaciones|schlafzimmer)', body_text)
                            
                            if bedrooms == 0 and "Studio" in body_text: bedrooms = 1 

                            bath_match = re.search(r'(\d+(?:[.,]\d+)?)\s*(?:shared\s+)?(baths?|salles? de bain|baños?|bagni|bäder)', body_text, re.IGNORECASE)
                            if bath_match: baths = float(bath_match.group(1).replace(',', '.'))

                            subtitle = driver.find_element(By.TAG_NAME, "h2").text
                            if "Entire" in subtitle or "Logement entier" in subtitle: room_type = "Entire home/apt"
                            elif "Private room" in subtitle or "Chambre privée" in subtitle: room_type = "Private room"
                            elif "Shared room" in subtitle or "Chambre partagée" in subtitle: room_type = "Shared room"
                        except: pass

                        has_kitchen = extract_amenity(r'(kitchen|مطبخ|cuisine|cocina|cucina|küche|cozinha)', body_text)
                        has_wifi = extract_amenity(r'(wifi|wi-fi|واي فاي|wlan)', body_text)
                        has_ac = extract_amenity(r'(air conditioning|ac|تكييف|climatisation|aire acondicionado|aria condizionata|klimaanlage|ar condicionado)', body_text)
                        has_heating = extract_amenity(r'(heating|تدفئة|chauffage|calefacción|riscaldamento|heizung|aquecimento)', body_text)
                        has_washer = extract_amenity(r'(washer|washing machine|غسالة|lave-linge|lavadora|lavatrice|waschmaschine|máquina de lavar)', body_text)
                        has_pool = extract_amenity(r'(pool|مسبح|piscine|piscina|pool)', body_text)

                        cleanliness_rating = extract_rating(r'cleanliness|النظافة|propreté|limpieza|pulizia|sauberkeit|limpeza', body_text)
                        accuracy_rating = extract_rating(r'accuracy|الدقة|précision|veracidad|precisione|genauigkeit|exatidão', body_text)
                        checkin_rating = extract_rating(r'check-in|تسجيل الوصول|arrivée|llegada|check-in|check-in', body_text)
                        communication_rating = extract_rating(r'communication|التواصل|communication|comunicación|comunicazione|kommunikation|comunicação', body_text)
                        location_rating = extract_rating(r'location|الموقع|emplacement|ubicación|posizione|standort|localização', body_text)
                        value_rating = extract_rating(r'value|القيمة|rapport qualité-prix|calidad-precio|qualità-prezzo|preis-leistungs-verhältnis|custo-benefício', body_text)

                        if person_capacity == 0 or beds == 0 or bedrooms == 0:
                            raise Exception(f"Missing structural data. Guests:{person_capacity}, Beds:{beds}, Rooms:{bedrooms}")

                        try:
                            # Price extraction is now the LAST step to ensure the sidebar has completely loaded
                            price_element = wait.until(EC.presence_of_element_located((
                                By.XPATH, "//*[contains(@data-section-id, 'BOOK_IT_SIDEBAR')]//span[contains(text(), '$') or contains(text(), '€') or contains(text(), '£') or contains(text(), 'kr') or contains(text(), 'ج.م')]"
                            )))
                            price = price_element.text
                        except:
                            raise Exception("Missing real price (sidebar not loaded)")

                        if price != "N/A":
                            price = price.replace('ج.م', '')
                            clean_price = re.sub(r'[^\d.]', '', price.replace(',', ''))
                            price = clean_price if clean_price else "N/A"
                            
                        if price == "N/A":
                            raise Exception("Price extraction failed")
                            
                        # Prevent duplicate properties on the same day
                        property_id = url.split('/rooms/')[1].split('?')[0] if '/rooms/' in url else name
                        if property_id in scraped_ids_this_day:
                            continue
                        scraped_ids_this_day.add(property_id)

                        city_data.append({
                            "property_name": name, 
                            "city": city.lower(), 
                            "check_in_date": check_in,
                            "day_of_week": day_of_week,
                            "scraped_price": price, 
                            "room_type": room_type,
                            "person_capacity": person_capacity,
                            "bedrooms": bedrooms,
                            "beds": beds,
                            "baths": baths,
                            "has_kitchen": has_kitchen,
                            "has_wifi": has_wifi,
                            "has_ac": has_ac,
                            "has_heating": has_heating,
                            "has_washer": has_washer,
                            "has_pool": has_pool,
                            "cleanliness_rating": cleanliness_rating,
                            "accuracy_rating": accuracy_rating,
                            "checkin_rating": checkin_rating,
                            "communication_rating": communication_rating,
                            "location_rating": location_rating,
                            "value_rating": value_rating,
                            "is_superhost_scraped": is_superhost,
                            "is_guest_favorite": is_fav, 
                            "rating_scraped": rating, 
                            "reviews_count": reviews, 
                            "url": url
                        })

                        total_scraped_city += 1
                        items_scraped += 1
                        print(f"[{city.upper()} - Day {day_count}/14] Progress: {total_scraped_city}/{total_target} | {day_of_week} | Price: {price}")
                        
                    except Exception as e:
                        print(f"  [!] Skipped property due to error: {e}")
                        continue

                if items_scraped == items_before_page:
                    print(f"[{city.upper()} - Day {day_count}/14] Warning: 0 items succeeded on this page. Aborting day to prevent infinite loop.")
                    break
                    
                if items_scraped < target_count:
                    page_offset += 18
                    
    finally:
        try: driver.quit()
        except: pass
        
    return city_data

def scrape_airbnb_data_kaggle():
    print("🚀 Starting Sequential Airbnb Web Scraping on Kaggle...")
    
    cities = ['amsterdam', 'athens', 'barcelona', 'berlin', 'budapest', 'lisbon', 'london', 'paris', 'rome', 'vienna']
    
    start_date = datetime(2026, 7, 13)
    date_list = [(start_date + timedelta(days=i)) for i in range(14)]
    
    output_path = "/kaggle/working/Airbnb_Scraped_Data.csv"
    
    # Checkpoint Feature: Check if we already have some cities saved
    if os.path.exists(output_path):
        print("📁 Found existing CSV! Resuming from where we left off...")
        df_existing = pd.read_csv(output_path)
        scraped_cities = df_existing['city'].unique().tolist()
        # Remove cities that are already done
        cities = [c for c in cities if c not in scraped_cities]
        print(f"✔️ Already scraped: {scraped_cities}")
        print(f"⏳ Remaining cities: {cities}")
    else:
        print("📁 No existing CSV found. Starting fresh.")
    
    print(f"\n⚡ Processing {len(cities)} cities one by one...")
    
    for city in cities:
        try:
            # Scrape 50 properties for this city
            data = scrape_city(city, date_list)
            
            # Save this city IMMEDIATELY to prevent data loss
            df_city = pd.DataFrame(data)
            if os.path.exists(output_path):
                # Append without headers
                df_city.to_csv(output_path, mode='a', header=False, index=False)
            else:
                # Create file with headers
                df_city.to_csv(output_path, index=False)
                
            print(f"✅ Finished scraping {city.upper()} and saved to CSV! (Rows: {len(data)})")
        except Exception as e:
            print(f"❌ Error scraping {city}: {e}")

    print(f"\n🎉 All cities completed! Data saved at: {output_path}")

if __name__ == "__main__":
    scrape_airbnb_data_kaggle()
