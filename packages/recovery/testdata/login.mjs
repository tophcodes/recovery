// Logs in like the web page and prints the decrypted entry, or "second factor".
import { decrypt, keys, token } from "./account.mjs";
const base = process.argv[2];
const login = await token(base);
const session = await login.json();
if (session.TwoFactorProviders2) {
  console.log("second factor");
} else if (login.ok) {
  const headers = { authorization: `Bearer ${session.access_token}` };
  const sync = await (await fetch(`${base}/api/sync`, { headers })).json();
  const user = decrypt(session.Key, keys());
  const entry = sync.ciphers[0];
  console.log(`${decrypt(entry.name, user)}: ${decrypt(entry.login.password, user)}`);
} else {
  console.log(JSON.stringify(session));
  process.exit(1);
}
