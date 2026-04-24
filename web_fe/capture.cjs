const puppeteer = require('puppeteer');
const fs = require('fs');
const path = require('path');

async function captureScreenshots() {
  const browser = await puppeteer.launch({
    headless: "new",
    args: ['--no-sandbox', '--disable-setuid-sandbox']
  });
  
  const page = await browser.newPage();
  await page.setViewport({ width: 1440, height: 900 });

  const themes = ['default', 'dhl'];
  const langs = ['ko', 'en'];

  const routes = [
    { url: '/#/login', name: 'login' },
    { url: '/#/dashboard', name: 'dashboard' },
    { url: '/#/inventory', name: 'inventory' },
    { url: '/#/expiry-tracking', name: 'expiry-tracking' },
    { url: '/#/expiry-list', name: 'expiry-list' },
    { url: '/#/motion-analysis', name: 'motion-analysis' },
    { url: '/#/stats-comprehensive', name: 'stats-comprehensive' },
    { url: '/#/stats-kpi', name: 'stats-kpi' },
    { url: '/#/stats-ai', name: 'stats-ai' },
    { url: '/#/logs', name: 'logs' },
    { url: '/#/area-detail?zone=A', name: 'area-detail' }
  ];

  for (const theme of themes) {
    const outputDir = path.join(__dirname, 'public', 'images', 'wireframes', theme);
    if (!fs.existsSync(outputDir)) {
      fs.mkdirSync(outputDir, { recursive: true });
    }

    for (const lang of langs) {
      console.log(`--- Processing Theme: ${theme}, Lang: ${lang} ---`);
      
      // Initial load to set localStorage
      await page.goto('http://localhost:3001/', { waitUntil: 'networkidle2' });
      await page.evaluate((t, l) => {
        localStorage.setItem('app_theme', t);
        localStorage.setItem('app_lang', l);
        localStorage.setItem('auth_token', 'mock-token');
      }, theme, lang);
      
      await page.reload({ waitUntil: 'networkidle2' });

      for (const route of routes) {
        const fileName = lang === 'ko' ? `${route.name}.png` : `${route.name}-en.png`;
        console.log(`Capturing ${fileName}...`);
        
        await page.goto(`http://localhost:3001${route.url}`, { waitUntil: 'networkidle2', timeout: 60000 });
        await new Promise(r => setTimeout(r, 1000)); // Wait for animations
        
        await page.screenshot({ 
          path: path.join(outputDir, fileName),
          fullPage: true 
        });
      }
    }
  }

  console.log('All variations captured successfully!');
  await browser.close();
}

captureScreenshots().catch(console.error);
