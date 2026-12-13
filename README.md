East Africa FX Explorer (View-Only Edition)
Animated, filterable trendlines of the Kenyan, Tanzanian, and Ugandan currencies against the US Dollar and the Euro (June 2000 – December 2026).

Data Protection & Access
This application is built to display aggregated exchange rate trends without exposing the underlying raw datasets.

Public Repository: Hosts only the frontend application code. All source spreadsheets and processed data files are excluded from version control.

Private Cloud Storage: Aggregated data views are stored in a restricted cloud directory accessible only to the repository owner.

Restricted Data Service: A lightweight server-side script acts as a proxy, validating requests and returning only the specific aggregated view required by the active chart. Bulk exports, directory listing, and high-volume requests are blocked.

View-Only Interface: The dashboard renders aggregated trendlines only. Raw daily records, tabular data views, and file download options are intentionally omitted.

Security Limitation: While this setup removes direct access to raw datasets and convenient export tools, any visual data rendered in a browser can still be manually transcribed or captured via network inspection. If strict access control is required, place the deployed site behind an authentication layer.

Initial Setup
Generate Aggregated Views: Place your master exchange rate spreadsheet into the designated local input directory and run the build script to generate the frontend assets and aggregated view files.

Configure Cloud Storage: Create a private folder in your cloud drive, upload the generated view files, and note the folder's unique identifier.

Deploy the Data Service: Create a new web application project in your script environment, paste the server-side handler code, and link it to your private folder ID. Deploy it as a web app accessible to public viewers (executing under your account permissions) and copy the resulting service URL.

Link & Rebuild: Add the service URL to your local frontend configuration file and re-run the build script to bundle the connection.

Publish: Push the frontend build to a clean repository and enable static site hosting in your repository settings.

Updating the Data
Replace the local master spreadsheet with your updated file and re-run the build script.

Upload the newly generated view files to your existing private cloud folder, overwriting the previous versions while keeping the exact same filenames. No redeployment of the web app or frontend is required.

Repository History Warning: If raw spreadsheets or daily data files were ever committed to an earlier version of your repository, they will remain accessible in the version history. Always deploy from a clean repository with a fresh commit history.

Methodology & Data Notes
Available Aggregations: Data is viewable by Weekly, Monthly, Quarterly, and Yearly intervals (calculated as either period averages or end-of-period values). Daily granularity is disabled.

Scorecard Calculations: Summary metrics are derived from weekly aggregations and may vary slightly from averages calculated directly from daily figures.

Euro Conversions: Euro exchange rates are calculated using a standard EUR/USD conversion series applied to the base USD rates rather than an independent feed.

Data Anomalies: The underlying datasets for Tanzania and Uganda contain isolated single-day spikes exceeding 5% that largely revert; these are preserved as supplied and noted within the interface.
