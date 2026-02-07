import streamlit as st

st.set_page_config(page_title="Simple Calculator", page_icon="🔢", layout="centered")

st.title("Simple Calculator")

col1, col2 = st.columns(2)

with col1:
    num1 = st.number_input("First number", value=0.0, format="%.6g")

with col2:
    num2 = st.number_input("Second number", value=0.0, format="%.6g")

operation = st.selectbox("Operation", ["Add (+)", "Subtract (−)", "Multiply (×)", "Divide (÷)"])

if st.button("Calculate", type="primary", use_container_width=True):
    if operation == "Add (+)":
        result = num1 + num2
        st.success(f"{num1} + {num2} = **{result}**")
    elif operation == "Subtract (−)":
        result = num1 - num2
        st.success(f"{num1} − {num2} = **{result}**")
    elif operation == "Multiply (×)":
        result = num1 * num2
        st.success(f"{num1} × {num2} = **{result}**")
    elif operation == "Divide (÷)":
        if num2 == 0:
            st.error("Cannot divide by zero.")
        else:
            result = num1 / num2
            st.success(f"{num1} ÷ {num2} = **{result}**")
