# Running the Application

1. Install Streamlit if it is not already installed:
   ```bash
   python3 -m pip install streamlit
   ```
2. Open the project directory in VS Code.
3. Run the following command in the terminal:
   ```bash
   python3 -m streamlit run main.py
   ```
4. Open `http://localhost:8501` in your browser.

## Module Integration

`main.py` acts as the central entry point and navigation controller for the application. Each teammate's Python module is imported into `mainDash.py` and displayed through its respective `render()` function when the corresponding sidebar page is selected.

Teammates should develop their assigned features within their respective Python files. There is no need to run each file separately.

To preview changes, save the modified file and select **Always rerun** in Streamlit to enable automatic updates.
https://mrustudentnow-l5s535gyrpghpreotxvnsx.streamlit.app/
