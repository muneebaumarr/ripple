import { expect, it } from "vitest";
import { certificateDocument } from "./AppreciationCertificate";

it("renders certificate facts and escapes donor-controlled text in the printable download", () => {
  const html = certificateDocument({
    donor_name: 'Amina <script>alert(1)</script> & Co',
    donation_date: "2026-12-05",
    reference: "RIPPLE-TEST",
    verification_status: "Collection verified",
    fictional_demo: true,
  });
  expect(html).toContain("Amina &lt;script&gt;alert(1)&lt;/script&gt; &amp; Co");
  expect(html).not.toContain("<script>");
  expect(html).toContain("RIPPLE-TEST");
  expect(html).toContain("Collection verified");
  expect(html).toContain("fictional demonstration record");
});
