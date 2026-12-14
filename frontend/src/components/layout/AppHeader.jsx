import { Logo } from "../common/Logo.jsx";

export function AppHeader({ notificationPermission, onRequestNotifications }) {
  return (
    <header className="mb-6 flex flex-col items-center gap-3 text-center">
      <Logo />
      {notificationPermission === "default" && (
        <button
          onClick={onRequestNotifications}
          className="whitespace-nowrap rounded-lg border border-slate-300 px-3 py-2 text-sm hover:bg-white"
        >
          Turn on notifications
        </button>
      )}
    </header>
  );
}
