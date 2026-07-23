import win32gui
import win32ts

from utils.logger import logger

# -------------------------------
# Windows Message Constants
# -------------------------------

WM_WTSSESSION_CHANGE = 0x02B1

WTS_SESSION_LOCK = 0x7
WTS_SESSION_UNLOCK = 0x8
WTS_SESSION_LOGON = 0x5
WTS_SESSION_LOGOFF = 0x6


class WindowsListener:

    def __init__(self, dispatcher):

        self.dispatcher = dispatcher

        logger.info("Initializing Windows Event Listener...")

        self.hwnd = None
        self.class_name = "WinOrbitHiddenWindow"

    def start(self):

        wc = win32gui.WNDCLASS()
        wc.lpszClassName = self.class_name
        wc.lpfnWndProc = self.window_proc

        try:
            class_atom = win32gui.RegisterClass(wc)

        except win32gui.error:
            class_atom = win32gui.GetClassInfo(
                None,
                self.class_name
            )[0]

        self.hwnd = win32gui.CreateWindow(
            class_atom,
            "WinOrbit",
            0,
            0,
            0,
            0,
            0,
            0,
            0,
            0,
            None,
        )

        logger.success("Hidden Win32 Window Created")

        win32ts.WTSRegisterSessionNotification(
            self.hwnd,
            win32ts.NOTIFY_FOR_THIS_SESSION
        )

        logger.success("Registered for Session Notifications")

        logger.info("Waiting for Windows Events...")

        win32gui.PumpMessages()

    def window_proc(self, hwnd, msg, wparam, lparam):

        if msg == WM_WTSSESSION_CHANGE:

            logger.info(f"Received Session Event : {wparam}")

            if wparam == WTS_SESSION_LOCK:

                logger.warning("🔒 SCREEN LOCKED")

                self.dispatcher.dispatch("SCREEN_LOCK")

            elif wparam == WTS_SESSION_UNLOCK:

                logger.success("🔓 SCREEN UNLOCKED")

                self.dispatcher.dispatch("SCREEN_UNLOCK")

            elif wparam == WTS_SESSION_LOGON:

                logger.info("User Logged In")

                self.dispatcher.dispatch("USER_LOGON")

            elif wparam == WTS_SESSION_LOGOFF:

                logger.info("User Logged Out")

                self.dispatcher.dispatch("USER_LOGOFF")

            else:

                logger.info(f"Unknown Session Event : {wparam}")

                self.dispatcher.dispatch(
                    "UNKNOWN_EVENT",
                    {
                        "event_id": wparam
                    }
                )

        return win32gui.DefWindowProc(hwnd, msg, wparam, lparam)

    def stop(self):

        if self.hwnd:

            win32ts.WTSUnRegisterSessionNotification(
                self.hwnd
            )

            win32gui.DestroyWindow(
                self.hwnd
            )

            logger.info("Windows Event Listener Stopped")