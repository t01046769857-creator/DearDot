const {defineConfig}=require('@playwright/test')
module.exports=defineConfig({testDir:'./e2e',workers:1,retries:0,timeout:210000,
 use:{baseURL:'http://127.0.0.1:5190',viewport:{width:1440,height:900},trace:'off',video:'off',screenshot:'off'},
 outputDir:'../artifacts/browser-'+Date.now()})