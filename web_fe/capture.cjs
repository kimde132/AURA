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

  page.on('console', msg => console.log('PAGE LOG:', msg.text()));
  page.on('pageerror', error => console.log('PAGE ERROR:', error.message));

  const outputDir = path.join(__dirname, 'public', 'images', 'wireframes', 'dhl');
  if (!fs.existsSync(outputDir)) {
    fs.mkdirSync(outputDir, { recursive: true });
  }

  console.log('Setting DHL Theme and English Language in localStorage...');
  await page.goto('http://localhost:3001/', { waitUntil: 'networkidle2' });
  await page.evaluate(() => {
    localStorage.setItem('app_theme', 'dhl');
    localStorage.setItem('app_lang', 'en');
  });
  
  console.log('Reloading to apply theme...');
  await page.reload({ waitUntil: 'networkidle2' });

  console.log('Navigating to login page...');
  await page.goto('http://localhost:3001/#/login', { waitUntil: 'networkidle2' });
  
  // Wait for the form to render
  await page.waitForSelector('#email', { timeout: 10000 });

  // Capture Login Page
  console.log('Capturing login...');
  await page.screenshot({ path: path.join(outputDir, 'login.png'), fullPage: true });

  // Perform Login
  console.log('Logging in...');
  await page.type('#email', 'admin@system.com');
  await page.type('#password', 'admin123!');
  await page.click('button[type="submit"]');
  
  // Wait for redirect to dashboard
  await new Promise(r => setTimeout(r, 1000));

  const routes = [
    { url: 'http://localhost:3001/#/dashboard', name: 'dashboard' },
    { url: 'http://localhost:3001/#/inventory', name: 'inventory' },
    { url: 'http://localhost:3001/#/expiry-tracking', name: 'expiry-tracking' },
    { url: 'http://localhost:3001/#/expiry-list', name: 'expiry-list' },
    { url: 'http://localhost:3001/#/plotter-queue', name: 'plotter-queue' },
    { url: 'http://localhost:3001/#/stats-comprehensive', name: 'stats-comprehensive' },
    { url: 'http://localhost:3001/#/stats-kpi', name: 'stats-kpi' },
    { url: 'http://localhost:3001/#/stats-ai', name: 'stats-ai' },
    { url: 'http://localhost:3001/#/logs', name: 'logs' },
    { url: 'http://localhost:3001/#/area-detail?zone=A', name: 'area-detail' }
  ];

  for (const route of routes) {
    console.log(`Capturing ${route.name}...`);
    await page.goto(route.url, { waitUntil: 'networkidle2', timeout: 60000 });
    
    // Give some time for animations/images to load
    await new Promise(r => setTimeout(r, 1500));
    
    await page.screenshot({ 
      path: path.join(outputDir, `${route.name}.png`),
      fullPage: true 
    });
  }

  console.log('All screenshots captured successfully!');
  await browser.close();
}

captureScreenshots().catch(console.error);
