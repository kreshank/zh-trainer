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

chrome.notifications.onButtonClicked.addListener((id, index) => {
  if (id !== NOTIFICATION_ID) return;
  chrome.notifications.clear(id);
  if (index === 0) {
    chrome.action.openPopup();
  } else if (index === 1) {
    chrome.alarms.create(ALARM_NAME, { delayInMinutes: 10 });
  }
});

chrome.notifications.onClicked.addListener((id) => {
  if (id === NOTIFICATION_ID) {
    chrome.notifications.clear(id);
    chrome.action.openPopup();
  }
});
