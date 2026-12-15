# Partner reporting sample (Windows steps)

## Files
- config.py : partner names, places, targets, indicators. Edit this to make it yours.
- make_data.py : invents three partners and their messy reports. Writes the data folder.
- cleaning.py : the checking code. Standardises a report and lists every problem. This is the heart of it.
- app.py : the app Anthony sees. Four tabs, with filters and a map.
- requirements.txt : what to install.
- .streamlit folder : sets the colour theme (keep it).

## Run it
1. Unzip to your Desktop. Open the folder in VS Code (File, Open Folder).
2. Open the terminal (Terminal, New Terminal).
3. Install: py -m pip install -r requirements.txt
4. Make the data: py make_data.py
5. Start the app: py -m streamlit run app.py
6. It opens at http://localhost:8501. Press Ctrl+C in the terminal to stop it.
If "py" is not found, use "python".

## The four tabs
1. What partners send : the three messy formats, then the standard format.
2. Checks : every issue found and what was done. Download button for the Excel report.
3. Programme view : filters for county and months, progress against target, women and girls, a map, trend, who reported, data quality score, gaps.
4. Try it with a report : upload a partner Excel or CSV file and watch it get checked live.

## Women and girls
Each partner also reports female headed households and women and girls reached. The app shows them as a share of the total. A new check stops any breakdown from being bigger than its total.

## The map
Place positions are approximate and set in PLACE_COORDS in config.py. Change them to match your places. The map needs internet to draw its background.

## How the data quality score works
Completeness: share of expected reports that arrived.
Timeliness: share of arrived reports sent by the due date (10th of the next month).
Accuracy: share of received values that passed the checks.
Score: the average of the three.

## Make it yours
- Names, places, targets, map positions: config.py. Then run: py make_data.py
- Colours: COLOURS at the top of app.py, and primaryColor in .streamlit/config.toml.
- Wording: the st.title, st.write and st.caption lines in app.py.
- If you already edited PARTNERS in the old make_data.py, copy that block into config.py.

## Get a link for Anthony (free)
1. Make a free GitHub account and a new public repository.
2. Upload every file, including the data and .streamlit folders.
3. Go to share.streamlit.io, sign in with GitHub, Create app, pick the repository, main file app.py.
4. Deploy. After a minute you get a link. Open it yourself just before you send it, because free apps sleep.

## Or screenshots
Open each tab and press Win + Shift + S.
