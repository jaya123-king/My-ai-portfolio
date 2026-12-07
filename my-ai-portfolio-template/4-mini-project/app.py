import os
import json
import streamlit as st
import pandas as pd

from dotenv import load_dotenv
from groq import Groq

load_dotenv()

client = Groq(
    api_key=os.environ.get("GROQ_API_KEY")
)

st.title("Students Marks AI Analytics")

uploaded_file = st.file_uploader(
    "Upload your CSV file",
    type="csv"
)

def calculate_statistics(df):

    numeric_df = df.select_dtypes(include="number")

    stats = {
        "mean": numeric_df.mean().to_dict(),
        "median": numeric_df.median().to_dict(),
        "minimum": numeric_df.min().to_dict(),
        "maximum": numeric_df.max().to_dict(),
        "standard_deviation": numeric_df.std().to_dict(),
        "total_records": len(df)
    }

    print(stats)

    return stats

if uploaded_file:

    df = pd.read_csv(uploaded_file)

    st.subheader("Students Data")
    st.dataframe(df)

    # Calculate statistics using Pandas
    stats = calculate_statistics(df)

    

    if st.button("Generate AI Analysis"):

        with st.spinner("Analyzing student performance..."):

            response = client.chat.completions.create(
                model="openai/gpt-oss-120b",
                messages=[
                    {
                        "role": "system",
                        "content": "You are a data analyst. Analyze the provided student statistics and give meaningful insights."
                    },
                    {
                        "role": "user",
                        "content": f"""
                        Analyze these student statistics:

                        {json.dumps(stats, indent=2)}

                        Provide:
                        1. Overall student performance
                        2. Subject-wise analysis
                        3. Highest and lowest performing subjects
                        4. Recommendations for improvement
                        """
                    }
                ],
                temperature=0.3
            )

            analysis = response.choices[0].message.content

            st.subheader("AI Generated Analysis")
            st.markdown(analysis)
