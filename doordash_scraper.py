import csv
import json
import random
from time import sleep

import openai as openai
import undetected_chromedriver as uc
from selenium.webdriver import Keys
from selenium.webdriver.common.by import By
from urllib.parse import urlparse, parse_qs
from selenium.webdriver.support import expected_conditions as EC

from selenium.webdriver.support.ui import WebDriverWait

openai.api_key = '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'


class DoordashScraper:
    """
        Scraper for extracting data from doordash.com for los_angeles city. Can be used for any city by changing road list
    """
    SITE_URL = 'https://www.doordash.com'
    roads_file = 'data/los_angeles_roads.json'
    output_file = 'data/outputs/los_angeles_stores.csv'

    def __init__(self, city='los angeles'):
        """
            We initialize the webdriver and get the stores that were already added in csv file
        """
        self.driver = None
        self.city = city
        self.output_file = self.get_output_filename()
        self.all_stores = self.get_existing_stores()

    def get_output_filename(self):
        city_modified = self.city.strip().replace(' ', '_')
        return f'data/outputs/{city_modified}_stores.csv'

    def get_driver(self):
        return uc.Chrome(options=self.get_options())

    def get_options(self):
        options = uc.ChromeOptions()
        # options.add_argument('--auto-open-devtools-for-tabs')
        options.add_argument("--user-data-dir=C:\\Users\\Administrator\\AppData\\Local\\Google\\Chrome\\User Data")
        options.add_argument("--profile-directory=Default")
        return options

    def get_existing_stores(self):
        """
            This reads the output file and checks what stores are already extracted
        :return: list of store
        """
        existing_stores = []
        try:
            with open(self.output_file, 'r') as f:
                reader = csv.DictReader(f)
                for store in reader:
                    existing_stores.append(store.get('Store url link', ''))
                f.close()
        except:
            pass
        if len(existing_stores) == 0:
            self.write_csv_heads()
        return existing_stores

    def write_csv_heads(self):
        """
           Writes head columns of output file
        """
        with open(self.output_file, 'w') as f:
            head = [
                "Name",
                "Cuisine category",
                "Keyword",
                "Phone number",
                "Address",
                "Store url link",
                "Star",
                "Rating count",
            ]
            writer = csv.DictWriter(f, fieldnames=head)
            writer.writerow({**{h: h for h in head}})
            f.close()

    def write_on_csv(self, stores, category):
        """
            Utility method for writing list of stores for a category in the output file
        :param stores:
        :param category:
        """
        with open(self.output_file, 'a') as f:
            head = [
                "Name",
                "Cuisine category",
                "Keyword",
                "Phone number",
                "Address",
                "Store url link",
                "Star",
                "Rating count",
            ]
            writer = csv.DictWriter(f, fieldnames=head)
            for store in stores:
                store_key = store.get('store_url', '')
                if store_key not in self.all_stores:
                    writer.writerow({
                        "Name": store.get('name', ''),
                        "Cuisine category": category,
                        "Keyword": store.get('keyword', ''),
                        "Phone number": store.get('phone', ''),
                        "Address": store.get('address', ''),
                        "Store url link": store.get('store_url', ''),
                        "Star": store.get('star', ''),
                        "Rating count": store.get('rating_count', '')
                    })

                # Updating the already extracted store list
                self.all_stores.append(store_key)
            f.close()

    def get_store_data(self, store_link):
        """
            Takes in the store link and extracts store data
        :param store_link:
        :return:store_data
        """
        if store_link in self.all_stores:
            return None

        self.driver.get(store_link)

        if self.driver.current_url in self.all_stores:
            return None

        sleep(5)
        store_data = {}
        try:
            try:
                store_data['name'] = self.driver.find_element(By.CSS_SELECTOR, 'h1').text
            except:
                store_data['name'] = ''
            try:
                store_data['keyword'] = self.driver.find_element(By.CSS_SELECTOR,
                                                                 '[data-testid=\"storeInfo\"] span[overflow]').text
            except:
                store_data['keyword'] = ''

            store_data['store_url'] = store_link
            try:
                store_data['star'] = self.driver.find_element(By.CSS_SELECTOR, '[data-testid=\"storeRatingInfo\"]').text
            except:
                store_data['star'] = ''
            try:
                store_data['rating_count'] = \
                    self.driver.find_elements(By.CSS_SELECTOR, '[data-testid="storeInfo"] span')[2].text \
                        .replace('(', '') \
                        .replace(')', '')
            except:
                store_data['rating_count'] = ''
            try:
                # Clicking the more info button by executing js because in case a modal appears, .click() does not work
                self.driver.execute_script('document.querySelector(`[data-anchor-id=\"MoreInfoButton\"]`).click();')
                sleep(random.randint(2, 3))

                more_info = self.driver.find_elements(By.CSS_SELECTOR,
                                                      '[data-anchor-id=\"IconInfoListCell\"]')
                store_data['address'] = more_info[0].get_attribute('innerText').replace('\n', ', ')
                store_data['phone'] = more_info[-1].get_attribute('innerText')
            except:
                store_data['address'] = self.driver.find_element(By.CSS_SELECTOR,
                                                                 'button[aria-label=\"Google map link\"]').get_attribute(
                    'innerText').replace('\n', ', ')
                store_data['phone'] = self.driver.find_element(By.CSS_SELECTOR,
                                                               'button[aria-label=\"Restaurant phone number link\"]').get_attribute(
                    'innerText').replace('\n', ', ')


        except Exception as e:
            print(e)

        return store_data
        # self.driver.back()

    def get_category_cuisines(self, category):
        """
        For specified category, we go to the url, traverse through all the stores and extract the store data and write
        on csv
        :param category:
        """
        category_url = f'{self.SITE_URL}?filterQuery-cuisine={category}'
        print(category_url)
        self.driver.get(category_url)

        sleep(random.randint(7, 9))
        stores = self.driver.find_elements(By.CSS_SELECTOR, 'a[data-anchor-id=StoreCard]')
        store_links = [f"{store.get_attribute('href')}" for store in stores]
        all_store_data = []
        for store in store_links:
            store_data = self.get_store_data(store_link=store)
            if store_data is None:
                print('Already extracted')
                continue
            print(store_data)
            all_store_data.append(store_data)
            sleep(random.randint(3, 5))

        print(f'Finished category {category} | Total stores {len(all_store_data)}')
        self.write_on_csv(stores=all_store_data, category=category)
        # return all_store_data

    def get_area_data(self, area):
        """
        This loads the homepage, searches for the given area and extracts data for all the category
        :param area:
        """
        self.driver.get(f'{self.SITE_URL}/')
        # self.driver.implicitly_wait(10)
        save_address = True
        try:
            # If a location is already selected, we have to search for location by clicking on dropdown
            dropdown = self.driver.find_element(By.CSS_SELECTOR, '[aria-controls=\"layout-address-picker\"]')
            dropdown.click()
            sleep(1)
            desktop_input = self.driver.find_element(By.CSS_SELECTOR, '[aria-controls=\"addressAutocompleteDropdown\"]')
        except Exception as e:
            # If it's the first time opening the site, we just pass the text to the input
            try:
                desktop_input = self.driver.find_element(
                    By.CSS_SELECTOR, 'input[aria-controls=\"desktopAddressSearchAutocomplete\"]')
                save_address = False

            except Exception as e:
                print(e)
                return

        desktop_input.send_keys(area)
        print('keys sent')
        sleep(2)
        desktop_input.send_keys(Keys.ENTER)

        if save_address:
            # For the dropdown search field we have to save the location
            sleep(1)
            try:
                self.driver.find_element(By.CSS_SELECTOR, '[data-anchor-id=\"AddressEditSave\"]').click()
                sleep(5)
            except Exception as e:
                print(f'Save address error {e}')

        # self.driver.find_element(By.CSS_SELECTOR, 'button[aria-label="Find Restaurants"]').click()
        # sleep(10)
        # return

        categories = self.driver.find_elements(By.CSS_SELECTOR, '[data-anchor-id=CuisineFilter]')
        category_list = [category.find_element(By.CSS_SELECTOR, 'span').text for category in categories]
        print(category_list)
        area_stores = []
        for category in category_list[1:]:
            self.get_category_cuisines(category=category)
            # area_stores.extend(category_data)

        print(f'Finished area {area}')

    def get_city_areas(self, city):
        completion = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {
                    "role": "system",
                    "content": f"Generate 100 street/area names of {city}. "
                               f"Only newline separated list, no extra characters"
                }
            ]
        )
        reply = completion.choices[0].message.content
        return reply.split('\n')

    def get_all_data(self):
        """
        This is the method to be called to get all area data
        """
        try:
            if self.city is None:
                with open(self.roads_file) as f:
                    roads = json.load(f)
                    f.close()
            else:
                roads = self.get_city_areas(self.city)

            for road in roads:
                print('Area', road)
                self.driver = self.get_driver()
                # self.activate_vpn()
                print('driver initialized')
                # For the driver's lifecycle, it will wait for 10 seconds until an element is found
                self.driver.implicitly_wait(10)
                try:
                    self.get_area_data(f'{road}, {self.city}')
                except:
                    pass
                self.driver.quit()

                if store_limit != -1 and len(self.all_stores) > store_limit:
                    return

                    # all_area_data = list({data.get('name', ''): data for data in all_area_data}.values())

        except Exception as e:
            print(e)
        self.driver.quit()

    def activate_vpn(self):
        sleep(5)
        self.driver.get('chrome-extension://bihmplhobchoageeokmgbdihknkjbknd/panel/index.html')

        connect_button_text = self.driver.find_element(By.XPATH, '//*[@id="ConnectionButton"]/span').text
        if connect_button_text == 'Connect':
            connect_button = self.driver.find_element(By.ID, 'ConnectionButton')
            connect_button.click()
        elif connect_button_text == 'Stop':
            connect_button = self.driver.find_element(By.ID, 'ConnectionButton')
            connect_button.click()
            wait = WebDriverWait(self.driver, 100)
            element = wait.until(
                EC.text_to_be_present_in_element((By.XPATH, '//*[@id="ConnectionButton"]/span'), "Connect"))
            connect_button = self.driver.find_element(By.ID, 'ConnectionButton')
            connect_button.click()
        self.driver.maximize_window()
        wait = WebDriverWait(self.driver, 100)


if __name__ == '__main__':
    city_name = input('City name: ')
    store_limit = int(input("Store limit: (Keep blank for no limit) : ") or "-1")
    scraper = DoordashScraper(city=city_name)
    scraper.get_all_data()
