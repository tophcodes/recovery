// Creates an account with one entry in an empty vault: register.mjs URL
import c from "node:crypto";
import { email, password, derive, encrypt, keys, token } from "./account.mjs";
const base = process.argv[2];
const post = async (path, body, headers = {}) => {
  const answer = await fetch(base + path, {
    method: "POST",
    headers: { "content-type": "application/json", ...headers },
    body: JSON.stringify(body),
  });
  if (!answer.ok) throw new Error(`${path}: ${answer.status} ${await answer.text()}`);
  return answer.text();
};
const user = c.randomBytes(64);
const { publicKey, privateKey } = c.generateKeyPairSync("rsa", {
  modulusLength: 2048,
  publicKeyEncoding: { type: "spki", format: "der" },
  privateKeyEncoding: { type: "pkcs8", format: "der" },
});
const mail = await post("/identity/accounts/register/send-verification-email", {
  email,
  name: "Test",
  receiveMarketingEmails: false,
});
await post("/identity/accounts/register/finish", {
  email,
  emailVerificationToken: mail.replace(/^"|"$/g, ""),
  masterPasswordHash: derive().hash,
  masterPasswordHint: null,
  kdf: 0,
  kdfIterations: derive().iterations,
  userSymmetricKey: encrypt(user, keys()),
  userAsymmetricKeys: {
    publicKey: publicKey.toString("base64"),
    encryptedPrivateKey: encrypt(privateKey, user),
  },
});
const { access_token } = await (await token(base)).json();
const text = (s) => encrypt(Buffer.from(s), user);
await post(
  "/api/ciphers",
  {
    encryptedFor: JSON.parse(Buffer.from(access_token.split(".")[1], "base64url")).sub,
    type: 1,
    name: text("Probe-Eintrag"),
    notes: null,
    favorite: false,
    login: { username: text("probe"), password: text("geheim-1"), uris: null, totp: null },
  },
  { authorization: `Bearer ${access_token}` },
);
