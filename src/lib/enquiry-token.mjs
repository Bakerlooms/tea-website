// Shared browser token collection; do not submit an empty or expired token.
// The automatic widget refreshes expired challenges. No token is stored outside the current form.
export async function readEnquiryToken(form, api=()=>globalThis.turnstile, pause=()=>new Promise(r=>setTimeout(r,250)), attempts=60) {
  if (!form.querySelector('.cf-turnstile')) return '';
  for (let i=0;i<attempts;i++) {
    const widget=api();
    const field=form.querySelector('input[name="cf-turnstile-response"]');
    let token=field?.value || '';
    if (widget && typeof widget.getResponse==='function') {
      try {
        if (widget.isExpired && widget.isExpired()) token='';
        else token=widget.getResponse() || token;
      } catch { /* use documented form field if widget lookup is unavailable */ }
    }
    if (typeof token==='string' && token.length>0 && token.length<=2048) return token;
    await pause();
  }
  throw new Error('captcha-not-ready');
}
