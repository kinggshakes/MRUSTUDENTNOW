## Running the Application

The application is hosted on Streamlit Community Cloud and can be accessed using the following link:

**Live Website:** [MRU Student Now](https://mrustudentnow-l5s535gyrpghpreotxvnsx.streamlit.app/)

Changes committed and pushed to the deployed GitHub branch will automatically be reflected on the live website. There is no need to manually redeploy the application after each update.

## Running Locally

To develop and test changes before pushing them to GitHub:

1. Install Streamlit if it is not already installed:
   ```bash
   python3 -m pip install streamlit
   ```
2. Open the project directory in VS Code.
3. Run the following command in the terminal:
   ```bash
   python3 -m streamlit run mainDash.py
   ```
4. Open `http://localhost:8501` in your browser.

To preview local changes automatically, save the modified file and select **Always rerun** in Streamlit.

## Module Integration

`mainDash.py` acts as the central entry point and navigation controller for the application. Each teammate's Python module is imported into `mainDash.py` and displayed through its respective `render()` function when the corresponding sidebar page is selected.

Teammates should develop their assigned features within their respective Python files. There is no need to run each file separately.

## Publishing Changes

1. Make and test changes locally.
2. Commit the modified files.
3. Push the commits to GitHub.
4. If working on a separate branch, merge the changes into the deployed branch.
5. Open the live website to view the updated application.

Streamlit automatically retrieves updates from the deployed GitHub branch, allowing all teammates to view the latest integrated version of the application through the same website link.
