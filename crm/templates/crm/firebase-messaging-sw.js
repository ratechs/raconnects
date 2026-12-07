
importScripts(
    "https://www.gstatic.com/firebasejs/13.4.0/firebase-app-compat.js"
);

importScripts(
    "https://www.gstatic.com/firebasejs/13.4.0/firebase-messaging-compat.js"
);

firebase.initializeApp({
    apiKey: "AIzaSyByaQDic3ObZFh6d_dmlcPwi_WZKzj67ZQ",
    authDomain: "raconnects-d0532.firebaseapp.com",
    projectId: "raconnects-d0532",
    storageBucket: "raconnects-d0532.firebasestorage.app",
    messagingSenderId: "935922690148",
    appId: "1:935922690148:web:ace119eedfdb305c571771",
    measurementId: "G-KRJKDW4LFN"
});

const messaging = firebase.messaging();

messaging.onBackgroundMessage((payload) => {
    const title =
        payload.notification?.title || "R&A CRM";

    const options = {
        body:
            payload.notification?.body ||
            "You have a new CRM notification.",
        data: payload.data || {}
    };

    self.registration.showNotification(title, options);
});

self.addEventListener("notificationclick", (event) => {
    event.notification.close();

    const targetUrl =
        event.notification.data?.url || "/";

    event.waitUntil(
        clients.matchAll({
            type: "window",
            includeUncontrolled: true
        }).then((windowClients) => {
            for (const client of windowClients) {
                if ("focus" in client) {
                    client.navigate(targetUrl);
                    return client.focus();
                }
            }

            return clients.openWindow(targetUrl);
        })
    );
});
