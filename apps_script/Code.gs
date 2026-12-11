/**
 * East Africa FX Explorer: data service.
 *
 * Reads eight small view files from a PRIVATE Google Drive folder and returns exactly one per request.
 * The Drive folder is never shared; this script runs as you, so it can read it on the visitor's behalf.
 *
 * Deploy: Deploy > New deployment > Web app > Execute as: Me > Who has access: Anyone.
 * Copy the /exec URL into config/config.js (FX_API).
 */
const FOLDER_ID = 'PASTE_PRIVATE_DRIVE_FOLDER_ID';

// The only things this service will ever return. There is no daily view, no listing, no bulk export.
const VIEWS = ['W', 'M', 'Q', 'Y'].reduce(function (acc, f) {
  return acc.concat(['avg', 'end'].map(function (a) { return f + '_' + a; }));
}, []);
const MAX_REQUESTS_PER_MINUTE = 120;   // whole service, all visitors together

function doGet(e) {
  const key = String((e && e.parameter && e.parameter.v) || '');
  if (VIEWS.indexOf(key) === -1) return reply_({ error: 'Unknown view.' });
  if (!withinBudget_()) return reply_({ error: 'The service is busy. Please try again in a minute.' });

  const files = DriveApp.getFolderById(FOLDER_ID).getFilesByName(key + '.json');
  if (!files.hasNext()) return reply_({ error: 'Data not available.' });
  return ContentService.createTextOutput(files.next().getBlob().getDataAsString())
    .setMimeType(ContentService.MimeType.JSON);
}

function reply_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

// Approximate global throttle (CacheService is not atomic, which is fine for a ceiling).
function withinBudget_() {
  const cache = CacheService.getScriptCache();
  const slot = 'rl' + Math.floor(Date.now() / 60000);
  const n = Number(cache.get(slot) || 0);
  if (n >= MAX_REQUESTS_PER_MINUTE) return false;
  cache.put(slot, String(n + 1), 120);
  return true;
}
