import { useRef, useState } from "react";
import { X } from "lucide-react";
import { authenticate, signOut, username } from "../services/api";

export default function AccountMenu({ busy }) {
  const dialog = useRef(null);
  const [register, setRegister] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const label = register ? "Create account" : "Sign in";
  const button = "cursor-pointer rounded-xl bg-accent px-4 py-2 text-sm font-medium text-canvas disabled:opacity-50";

  async function submit(event) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    setPending(true);
    setError("");
    try {
      await authenticate(register, fields.get("username"), fields.get("password"));
    } catch (err) {
      const detail = err.response?.data?.detail;
      setError(typeof detail === "string" ? detail : "Please try again.");
      setPending(false);
    }
  }

  if (username) {
    return (
      <>
        <span className="max-w-28 truncate text-sm font-medium text-ink lg:max-w-48" title={username}>
          {username}
        </span>
        <button disabled={busy} className={button + " shrink-0"} onClick={signOut}>
          Sign out
        </button>
      </>
    );
  }

  return (
    <>
      <button className={button} disabled={busy} onClick={() => dialog.current.showModal()}>
        Sign in
      </button>
      <dialog ref={dialog} aria-labelledby="account-title"
        className="m-auto w-[min(92vw,24rem)] rounded-2xl border border-line bg-surface p-6 text-ink shadow-xl backdrop:bg-black/45"
        onClose={() => {
          dialog.current.querySelector("form").reset();
          setRegister(false);
          setError("");
        }}>
        <form className="space-y-4" onSubmit={submit}>
          <div className="flex items-center justify-between">
            <h2 id="account-title" className="text-xl font-semibold">{label}</h2>
            <button type="button" aria-label="Close" onClick={() => dialog.current.close()}>
              <X size={20} />
            </button>
          </div>
          <p className="text-sm text-secondary">Sign in to save future PDFs and chats. Your current guest session will be cleared.</p>
          <label className="block text-sm">Username
            <input className="mt-1 w-full rounded-lg border border-line bg-canvas p-3"
              name="username" autoComplete="username" required pattern="[a-zA-Z0-9_\-]{3,32}"
              title="3–32 letters, numbers, underscores or hyphens" />
          </label>
          <label className="block text-sm">Password
            <input className="mt-1 w-full rounded-lg border border-line bg-canvas p-3"
              name="password" type="password" required minLength={12} maxLength={128}
              placeholder="At least 12 characters"
              autoComplete={register ? "new-password" : "current-password"} />
          </label>
          {error && <p role="alert" className="text-sm text-danger">{error}</p>}
          <button disabled={pending} className={button + " w-full"}>{pending ? "Please wait…" : label}</button>
          <button type="button" disabled={pending} className="w-full cursor-pointer text-sm text-accent"
            onClick={() => { setRegister(!register); setError(""); }}>
            {register ? "Already registered? Sign in" : "Create an account"}
          </button>
        </form>
      </dialog>
    </>
  );
}
