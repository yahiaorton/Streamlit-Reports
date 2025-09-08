from dotenv import load_dotenv
import os
import pyodbc
import streamlit as st
import pandas as pd
import io

@st.cache_resource
def load_env():
    load_dotenv()
    return {
        "server": os.getenv("DB_SERVER"),
        "database": os.getenv("DB_NAME"),
        "username": os.getenv("DB_USER"),
        "password": os.getenv("DB_PASSWORD"),
        "driver": os.getenv("DB_DRIVER"),
    }

env = load_env()

conn_str = (
    f"DRIVER={env['driver']};"
    f"SERVER={env['server']};"
    f"DATABASE={env['database']};"
    f"UID={env['username']};"
    f"PWD={env['password']};"
    f"TrustServerCertificate=yes;"
)

st.set_page_config(
    page_title="Data Reports",
    layout="wide",
)
militaryTab, custodiesTab = st.tabs(["Military", "Custodies"])

with militaryTab:
    st.title("Military Status Report")
    st.write("Filter employees by Company ID and/or Employee IDs.")
    militaryBtn = st.button("Generate Military Report"):

with custodiesTab:
    st.title("Custodies Data Report")
    st.write("Filter custodies by Company ID and/or Employee IDs.")
    custodiesBtn = st.button("Generate Custodies Report"):

st.sidebar.header("Filters")
company_id = st.sidebar.text_input("Company ID", value="1")
employee_ids_input = st.sidebar.text_input("Employee IDs (comma separated)")
child_checkbox = st.sidebar.checkbox("With Children?")

if employee_ids_input.strip():
    employee_ids = employee_ids_input.strip()
else:
    employee_ids = None

if child_checkbox:
    child = 1
else:
    child = 0

# Example: call stored procedure
def call_military_procedure(conn, person_ids, company_id, with_child):
    cursor = conn.cursor()
    cursor.execute(
        """
        EXEC dbo.Rpt_Personnel_Military_Data
            @Str_ID=?,
            @Org_IDs=?,
            @Company_ID=?,
            @Person_Inst_IDs=?,
            @Org_Type=?,
            @Business_Entity_ID=?,
            @WithChilds=?,
            @Military_Status=?,
            @Financial_Company_IDs=?
        """,
        (
            92,             # @Str_ID (int)
            None,           # @Org_IDs (nvarchar(max))
            company_id,     # @Company_ID (int)
            person_ids,     # @Person_Inst_IDs (nvarchar(max))
            None,           # @Org_Type (nvarchar(max))
            1,              # @Business_Entity_ID (int)
            with_child,     # @WithChilds (bit)
            None,           # @Military_Status (nvarchar(20))
            None            # @Financial_Company_IDs (nvarchar(max))
        )
    )
    rows = cursor.fetchall()
    columns = [col[0] for col in cursor.description]  # extract column names

    df = pd.DataFrame.from_records(rows, columns=columns)
    return df

def call_custodies_procedure(conn, person_ids, company_id, with_child):
    cursor = conn.cursor()
    cursor.execute(
        """
        EXEC dbo.Rpt_Personnel_Custodies_Data
            @Str_ID=?,
            @Org_IDs=?,
            @Company_ID=?,
            @Person_Inst_IDs=?,
            @Org_Type=?,
            @Business_Entity_ID=?,
            @WithChilds=?,
            @Employee_Status=?,
            @Financial_Company_IDs=?,
            @Custody_IDs=?
        """,
        (
            92,             # @Str_ID (int)
            None,           # @Org_IDs (nvarchar(max))
            company_id,     # @Company_ID (int)
            person_ids,     # @Person_Inst_IDs (nvarchar(max))
            None,           # @Org_Type (nvarchar(max))
            1,              # @Business_Entity_ID (int)
            with_child,     # @WithChilds (bit)
            None,           # @Employee_Status (nvarchar(max))
            None,           # @Financial_Company_IDs (nvarchar(max))
            None            # @Custody_IDs (nvarchar(max))
        )
    )
    rows = cursor.fetchall()
    columns = [col[0] for col in cursor.description]  # extract column names

    df = pd.DataFrame.from_records(rows, columns=columns)
    return df

try:
    conn = pyodbc.connect(conn_str)
    output = io.BytesIO()

    with militaryTab:
        if militaryBtn:
            militaryResult = call_military_procedure(conn, employee_ids, company_id, child)
            st.dataframe(militaryResult)
            with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
                militaryResult.to_excel(writer, index=False, sheet_name="Military")
            st.download_button("Download Military Data", output.getvalue(), "military_data.xlsx")
    
    with custodiesTab:
        if custodiesBtn:
            custodiesResult = call_custodies_procedure(conn, employee_ids, company_id, child)
            st.dataframe(custodiesResult)
            with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
                custodiesResult.to_excel(writer, index=False, sheet_name="Custodies")
            st.download_button("Download Custodies Data", output.getvalue(), "custodies_data.xlsx")
    
    conn.close()
except Exception as e:
    print("Connection failed:", e)

