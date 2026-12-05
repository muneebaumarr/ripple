import { useEffect, useRef } from "react";
import { Droplet, Heart } from "lucide-react";
import { Button } from "../../components/ui/Button";
import type { Certificate } from "../demo/models";

const escapeText = (value: string) => value.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");

export function certificateDocument(certificate: Certificate): string {
  const { donor_name, donation_date, reference, verification_status, fictional_demo } = certificate;
  return `<!doctype html><html lang="en"><meta charset="utf-8">
<title>Ripple Certificate of Appreciation</title>
<style>
:root{color:#601b25;background:#faf8f4;font-family:"Plus Jakarta Sans",system-ui,sans-serif}
body{max-width:48rem;margin:2rem auto;padding:1rem}
article{background:#fff8f4;border:2px solid #a52b35;border-radius:2rem;text-align:center;padding:clamp(1rem,6vw,4rem)}
.brand{font-size:1.5rem;font-weight:800;color:#a52b35}.brand svg{vertical-align:middle}
h1{font-size:clamp(1.7rem,6vw,3rem);margin:1rem 0} h2{font-size:2rem}
dt{font-weight:700} dd{margin:0 0 1rem;overflow-wrap:anywhere}
button{color:white;background:#a52b35;border:0;border-radius:2rem;padding:.8rem 1.4rem;margin-top:1rem;cursor:pointer}
@media print{button{display:none}body{margin:0}article{break-inside:avoid}}
</style>
<article><header class="brand"><svg width="28" height="28" viewBox="0 0 24 24" aria-hidden="true"><path fill="#a52b35" d="M12 2C8 8 4 11 4 15a8 8 0 0 0 16 0c0-4-4-7-8-13"/><path fill="white" d="M12 18l-3.2-3.1c-2-2 1-4.5 3.2-2 2.2-2.5 5.2 0 3.2 2z"/></svg> Ripple</header>
<h1>Certificate of Appreciation</h1><p>Presented with thanks to</p>
<h2>${escapeText(donor_name)}</h2>
<dl><dt>Donation date</dt><dd>${escapeText(donation_date)}</dd>
<dt>Verification status</dt><dd>${escapeText(verification_status)}</dd>
<dt>Certificate reference</dt><dd>${escapeText(reference)}</dd></dl>
<p>Issued by Ripple in appreciation of a verified donation.${fictional_demo ? " This is a fictional demonstration record." : ""}</p>
</article><button onclick="window.print()">Print certificate</button></html>`;
}

export function AppreciationCertificate({ certificate }: { certificate: Certificate }) {
  const urls = useRef<string[]>([]);
  useEffect(() => () => urls.current.splice(0).forEach((url) => URL.revokeObjectURL(url)), []);
  function getUrl() {
    const url = URL.createObjectURL(new Blob([certificateDocument(certificate)], { type: "text/html" }));
    urls.current.push(url);
    return url;
  }

  function download() {
    const link = document.createElement("a");
    link.href = getUrl();
    link.download = `${certificate.reference}.html`;
    link.click();
  }

  return (
    <details className="mt-4 rounded-2xl border border-ripple-rose p-4">
      <summary className="cursor-pointer font-bold text-ripple-red">View appreciation certificate</summary>
      <article className="mt-4 rounded-2xl border-2 border-ripple-red bg-ripple-white p-4 text-center text-ripple-ink sm:p-8">
        <p className="flex items-center justify-center gap-2 font-extrabold text-ripple-red">
          <span className="relative grid size-8 place-items-center" aria-hidden="true">
            <Droplet size={32} className="fill-ripple-red" /><Heart size={11} className="absolute top-3.5 fill-white text-white" />
          </span>
          Ripple
        </p>
        <h3 className="mt-4 text-xl font-extrabold">Certificate of Appreciation</h3>
        <p className="mt-2">Presented with thanks to <strong>{certificate.donor_name}</strong></p>
        <p className="mt-2 text-sm">Donation date: <time dateTime={certificate.donation_date}>{certificate.donation_date}</time></p>
        <p className="text-sm">{certificate.verification_status}</p>
        <p className="mt-2 break-all text-xs">{certificate.reference}</p>
        <p className="mt-3 text-sm">Issued by Ripple in appreciation of a verified donation.{certificate.fictional_demo && " This is a fictional demonstration record."}</p>
      </article>
      <div className="mt-4 flex flex-wrap gap-2">
        <Button onClick={download}>Download certificate</Button>
        <Button variant="secondary" onClick={() => { window.open(getUrl(), "_blank", "noopener,noreferrer"); }}>Open print view</Button>
      </div>
    </details>
  );
}
