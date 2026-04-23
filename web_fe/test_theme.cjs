const puppeteer = require('puppeteer');

async function testTheme() {
  const browser = await puppeteer.launch({
    headless: "new",
    args: ['--no-sandbox', '--disable-setuid-sandbox']
  });
  
  const page = await browser.newPage();
  
  console.log('Navigating to login...');
  await page.goto('http://localhost:3001/#/login', { waitUntil: 'networkidle2' });
  
  // Login
  await page.waitForSelector('#email');
  await page.type('#email', 'admin@system.com');
  await page.type('#password', 'admin123!');
  await page.click('button[type="submit"]');
  
  // Wait for dashboard to load
  await page.waitForSelector('[data-action="toggle-theme"]');
  
  console.log('Current body classes:', await page.evaluate(() => document.body.className));
  
  const bgColor1 = await page.evaluate(() => {
    const el = document.querySelector('.bg-primary');
    return el ? window.getComputedStyle(el).backgroundColor : null;
  });
  console.log('Primary background color before click:', bgColor1);

  console.log('Clicking theme toggle...');
  await page.click('[data-action="toggle-theme"]');
  
  // Wait a bit
  await new Promise(r => setTimeout(r, 500));
  
  console.log('Current body classes after click:', await page.evaluate(() => document.body.className));
  
  const vars = await page.evaluate(() => {
    const el = document.querySelector('.bg-primary') || document.body;
    const style = window.getComputedStyle(el);
    return {
      bgPrimary: style.backgroundColor,
      colorPrimary: style.getPropertyValue('--color-primary').trim()
    };
  });
  console.log('Variables after click:', vars);
  
  await page.screenshot({ path: 'public/images/wireframes/dhl_theme_preview.png', fullPage: true });
  console.log('Saved screenshot to public/images/wireframes/dhl_theme_preview.png');

  await browser.close();
}

testTheme().catch(console.error);
