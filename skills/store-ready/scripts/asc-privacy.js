// App Store Connect › App Privacy has no API. These helpers make the web form scriptable.
// Open https://appstoreconnect.apple.com/apps/<appId>/distribution/privacy (signed in), then run this whole file
// once in the page (DevTools console, or your browser tool's "evaluate JS"). Each helper returns a short result.
// Run one step at a time and wait ~3 s after each button, the form animates between steps:
//
//   privacy.btn('Get Started'); privacy.tick('Yes'); privacy.btn('Save')   // "Do you collect data?" Yes/No
//   privacy.check('EMAIL_ADDRESS', 'CUSTOMER_SUPPORT'); privacy.btn('Save') // data types (ids: SELECT_CATEGORIES_checkbox_<TYPE>)
//   privacy.setup('Email Address')                                          // then, per data type:
//   privacy.tick('App Functionality'); privacy.btn('Next')                   //   purposes
//   privacy.tick('Yes, '); privacy.btn('Next')                               //   linked to the user? ("Yes, email…")
//   privacy.btn('Next') until the tracking question, then
//   privacy.tick('No, we do not'); privacy.btn('Save')                       //   used for tracking?
//   Radio labels differ per data type: privacy.dump() shows the exact wording; tick() matches the start.
//   ...repeat setup() per type, then privacy.btn('Publish') twice (the second confirms the dialog)
//   privacy.dump()                                                           // read what's on screen when unsure
window.privacy = {
  tick(label) {
    const l = [...document.querySelectorAll('label')].find((x) => x.innerText.trim().startsWith(label));
    if (!l) return 'no label ' + label;
    const i = document.getElementById(l.htmlFor) || l.querySelector('input');
    if (i && !i.checked) i.click();
    return label + ' ' + String(i && i.checked);
  },
  check(...types) {
    return types.map((t) => {
      const e = document.getElementById('SELECT_CATEGORIES_checkbox_' + t);
      if (!e) return 'missing ' + t;
      if (!e.checked) e.click();
      return t + ' ' + e.checked;
    }).join(', ');
  },
  btn(text) {
    const b = [...document.querySelectorAll('button')].filter((x) => x.textContent.trim() === text).pop();
    if (!b) return 'no button ' + text;
    b.click();
    return 'clicked ' + text;
  },
  setup(type) {
    const p = [...document.querySelectorAll('p')].find((x) => x.textContent.trim() === 'Set Up ' + type);
    if (!p) return 'no "Set Up ' + type + '"';
    for (let e = p, i = 0; i < 4 && e; i++, e = e.parentElement) e.click();
    return 'opened ' + type;
  },
  dump() {
    return (document.querySelector('[role=dialog]') || document.body).innerText.slice(0, 1800);
  },
};
'privacy helpers ready';
