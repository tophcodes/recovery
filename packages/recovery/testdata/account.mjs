// The account of the test vault and the cryptography a client does for it.
import c from "node:crypto";
export const email = "test@example.com";
export const password = "nur-ein-test";
export const derive = () => {
  const iterations = 600000;
  const master = c.pbkdf2Sync(password, email, iterations, 32, "sha256");
  return {
    iterations,
    master,
    hash: c.pbkdf2Sync(master, password, 1, 32, "sha256").toString("base64"),
  };
};
const expand = (info) =>
  c.createHmac("sha256", derive().master).update(`${info}\x01`).digest();
// Encryption key and authentication key, 32 bytes each.
export const keys = () => Buffer.concat([expand("enc"), expand("mac")]);
export const encrypt = (data, key) => {
  const iv = c.randomBytes(16);
  const cipher = c.createCipheriv("aes-256-cbc", key.subarray(0, 32), iv);
  const body = Buffer.concat([cipher.update(data), cipher.final()]);
  const mac = c.createHmac("sha256", key.subarray(32)).update(iv).update(body).digest();
  return `2.${[iv, body, mac].map((b) => b.toString("base64")).join("|")}`;
};
export const decrypt = (text, key) => {
  const [iv, body] = text.slice(2).split("|").map((s) => Buffer.from(s, "base64"));
  const cipher = c.createDecipheriv("aes-256-cbc", key.subarray(0, 32), iv);
  return Buffer.concat([cipher.update(body), cipher.final()]);
};
export const token = (base) =>
  fetch(`${base}/identity/connect/token`, {
    method: "POST",
    body: new URLSearchParams({
      grant_type: "password",
      username: email,
      password: derive().hash,
      scope: "api offline_access",
      client_id: "web",
      deviceType: "9",
      deviceIdentifier: c.randomUUID(),
      deviceName: "test",
    }),
  });
