import requests
import sqlite3
import pandas as pd
import numpy as np
from bs4 import BeautifulSoup
from datetime import datetime

URL = "https://web.archive.org/web/20230908091635/https://en.wikipedia.org/wiki/List_of_largest_banks"
table_attributes = ['Name', "MC_USD_Billion"]
csv_file = "./Largest_banks_data.csv"
db_name = "Banks.db"
table_name = "Largest_banks"
log_file = "code_log.txt"

def log_progress (message):
    now = datetime.now()
    timestamp = now. strftime('%Y-%h-%d-%H:%M: %S')
    with open(log_file, "a") as f:
        f.write(f"{timestamp} : {message} \n")
    
# first log entry
log_progress("Preliminaries complete. Initiating ETL process")

def extract(URL):
    page = requests.get (URL).text
    data = BeautifulSoup(page, "html.parser")
    df = pd.DataFrame(columns = table_attributes)
    tables =  data.find_all("tbody")
    rows = tables[0]
    for row in rows.find_all("tr"):
        col = row.find_all("td")
        if len(col) != 0:
            bank_name = col[1].text.strip()
            market_cap_string = col[2].text.strip()
            market_cap = float(market_cap_string)
            data_dict = {"Name" : bank_name, "MC_USD_Billion" : market_cap}
            df1 = pd.DataFrame(data_dict, index=[0])
            df = pd.concat([df, df1], ignore_index=True)
    return df

df = extract(URL)
print(df)

log_progress("Data extraction complete. Initiating Transformation process")
    
def transform(df):
    rate_df = pd.read_csv("./exchange_rate.csv")
    exchange_rate = rate_df.set_index("Currency")["Rate"].to_dict()
    gbp = float(exchange_rate['GBP'])
    df['MC_GBP_Billion'] = [np.round(x * gbp, 2) for x in df['MC_USD_Billion']]
    
    eur = float(exchange_rate['EUR'])
    df['MC_EUR_Billion'] = [np.round(x * eur, 2) for x in df['MC_USD_Billion']]
    
    inr = float(exchange_rate['INR'])
    df['MC_INR_Billion'] = [np.round(x * inr, 2) for x in df['MC_USD_Billion']]
    
    return df
    
transformed_data = transform(df)
print(transformed_data)

log_progress("Data transformation complete. Initiating Loading process")

def load_to_csv(df, csv_path):
    df.to_csv(csv_path)
    
load_to_csv(transformed_data, csv_file)
log_progress("Data saved to CSV file")

def load_to_db(df, connection, table_name):
    df.to_sql(table_name, connection, if_exists='replace', index=False)

connection = sqlite3.connect(db_name)
log_progress("SQL Connection initiated")

load_to_db(df, connection, table_name)
log_progress("Data loaded to Database as a table, Executing queries")

def run_query(query, connection):
    print(query)
    query_output = pd.read_sql(query, connection)
    print(query_output)
    print("\n")

run_query("SELECT * FROM Largest_banks", connection)
run_query("SELECT AVG(MC_GBP_Billion) FROM Largest_banks", connection)
run_query("SELECT Name from Largest_banks LIMIT 5", connection)

log_progress("Process Complete")

connection.close()
log_progress("Server Connection closed")