const ALARM_NAME = 'zhtrainer-hourly';
const NOTIFICATION_ID = 'zhtrainer-practice';

chrome.runtime.onInstalled.addListener(() => {
  chrome.alarms.create(ALARM_NAME, {
    periodInMinutes: 60,
  });
});

chrome.alarms.onAlarm.addListener((alarm) => {
  if (alarm.name === ALARM_NAME) {
    chrome.notifications.create(NOTIFICATION_ID, {
      type: 'basic',
      iconUrl: chrome.runtime.getURL('icons/icon48.png'),
      title: 'ZhTrainer',
      message: 'Ready for your next phrase?',
      buttons: [
        { title: 'Practice now' },
        { title: 'Snooze 10m' },
      ],
    });
  }
});

async function openPracticePopup() {
  try {
    const win = await chrome.windows.getLastFocused();
    if (win?.id != null) {
      await chrome.windows.update(win.id, { focused: true });
    }
    await chrome.action.openPopup();
  } catch (_) {
    // No active window or openPopup not allowed (e.g. no window focused)
    // User can click the extension icon to open the popup
  }
}

chrome.notifications.onButtonClicked.addListener((id, index) => {
  if (id !== NOTIFICATION_ID) return;
  chrome.notifications.clear(id);
  if (index === 0) {
    openPracticePopup();
  } else if (index === 1) {
    chrome.alarms.create(ALARM_NAME, { delayInMinutes: 10 });
  }
});

chrome.notifications.onClicked.addListener((id) => {
  if (id === NOTIFICATION_ID) {
    chrome.notifications.clear(id);
    openPracticePopup();
  }
});
