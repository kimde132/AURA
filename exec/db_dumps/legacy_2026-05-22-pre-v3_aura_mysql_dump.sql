-- MySQL dump 10.13  Distrib 8.4.9, for Linux (x86_64)
--
-- Host: localhost    Database: aura
-- ------------------------------------------------------
-- Server version	8.4.9

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `alert_settings`
--

DROP TABLE IF EXISTS `alert_settings`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `alert_settings` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `site_id` varchar(36) NOT NULL,
  `alert_type` varchar(50) NOT NULL,
  `threshold_value` int NOT NULL,
  `threshold_unit` varchar(20) NOT NULL,
  `is_active` tinyint(1) NOT NULL DEFAULT '1',
  `updated_by` varchar(36) NOT NULL,
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_site_alert_type` (`site_id`,`alert_type`),
  CONSTRAINT `alert_settings_ibfk_1` FOREIGN KEY (`site_id`) REFERENCES `sites` (`site_id`)
) ENGINE=InnoDB AUTO_INCREMENT=19 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `alert_settings`
--

LOCK TABLES `alert_settings` WRITE;
/*!40000 ALTER TABLE `alert_settings` DISABLE KEYS */;
INSERT INTO `alert_settings` VALUES (1,'site-001','expiry_warning',30,'days',1,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(2,'site-001','expiry_critical',7,'days',1,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(3,'site-001','stock_overstock',105,'percent',1,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(4,'site-001','stock_watch',95,'percent',1,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(5,'site-001','stock_warning',70,'percent',1,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(6,'site-001','stock_critical',20,'percent',1,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(7,'site-001','out_of_stock',0,'qty',1,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(8,'site-001','fps_low',25,'fps',1,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(9,'site-001','ocr_accuracy_low',80,'percent',1,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(10,'site-002','expiry_warning',30,'days',1,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(11,'site-002','expiry_critical',7,'days',1,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(12,'site-002','stock_overstock',105,'percent',1,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(13,'site-002','stock_watch',95,'percent',1,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(14,'site-002','stock_warning',70,'percent',1,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(15,'site-002','stock_critical',20,'percent',1,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(16,'site-002','out_of_stock',0,'qty',1,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(17,'site-002','fps_low',25,'fps',1,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(18,'site-002','ocr_accuracy_low',80,'percent',1,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01');
/*!40000 ALTER TABLE `alert_settings` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `camera_roi_mappings`
--

DROP TABLE IF EXISTS `camera_roi_mappings`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `camera_roi_mappings` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `site_id` varchar(36) NOT NULL,
  `camera_id` varchar(50) NOT NULL COMMENT 'ê³ ì • ì¹´ë©”ë¼ ì‹ë³„ìž',
  `plotter_id` varchar(36) NOT NULL COMMENT 'í•´ë‹¹ ì¹´ë©”ë¼ê°€ ê°ì‹œí•˜ëŠ” í”Œë¡œí„°',
  `zone_id` varchar(36) DEFAULT NULL,
  `section_id` int DEFAULT NULL COMMENT 'ë§¤í•‘ëœ Section (ì„ íƒ)',
  `description` varchar(200) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_camera_plotter` (`camera_id`,`plotter_id`),
  KEY `site_id` (`site_id`),
  KEY `plotter_id` (`plotter_id`),
  KEY `zone_id` (`zone_id`),
  KEY `section_id` (`section_id`),
  CONSTRAINT `camera_roi_mappings_ibfk_1` FOREIGN KEY (`site_id`) REFERENCES `sites` (`site_id`),
  CONSTRAINT `camera_roi_mappings_ibfk_2` FOREIGN KEY (`plotter_id`) REFERENCES `plotters` (`plotter_id`),
  CONSTRAINT `camera_roi_mappings_ibfk_3` FOREIGN KEY (`zone_id`) REFERENCES `zones` (`zone_id`),
  CONSTRAINT `camera_roi_mappings_ibfk_4` FOREIGN KEY (`section_id`) REFERENCES `sections` (`section_id`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `camera_roi_mappings`
--

LOCK TABLES `camera_roi_mappings` WRITE;
/*!40000 ALTER TABLE `camera_roi_mappings` DISABLE KEYS */;
INSERT INTO `camera_roi_mappings` VALUES (1,'site-001','camera-001','plotter-001','zone-A',NULL,'한사랑 플로터-001 감시 카메라','2026-05-20 07:12:01','2026-05-20 07:12:01'),(2,'site-002','camera-002','plotter-002','zone-C',NULL,'365약국 플로터-002 감시 카메라','2026-05-20 07:12:01','2026-05-20 07:12:01');
/*!40000 ALTER TABLE `camera_roi_mappings` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `capacity_settings`
--

DROP TABLE IF EXISTS `capacity_settings`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `capacity_settings` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `site_id` varchar(36) NOT NULL,
  `sku_id` varchar(36) NOT NULL,
  `section_id` int DEFAULT NULL,
  `standard_qty` int NOT NULL,
  `updated_by` varchar(36) NOT NULL,
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_site_sku_section` (`site_id`,`sku_id`,`section_id`),
  KEY `sku_id` (`sku_id`),
  KEY `section_id` (`section_id`),
  CONSTRAINT `capacity_settings_ibfk_1` FOREIGN KEY (`site_id`) REFERENCES `sites` (`site_id`),
  CONSTRAINT `capacity_settings_ibfk_2` FOREIGN KEY (`sku_id`) REFERENCES `skus` (`sku_id`),
  CONSTRAINT `capacity_settings_ibfk_3` FOREIGN KEY (`section_id`) REFERENCES `sections` (`section_id`)
) ENGINE=InnoDB AUTO_INCREMENT=27 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `capacity_settings`
--

LOCK TABLES `capacity_settings` WRITE;
/*!40000 ALTER TABLE `capacity_settings` DISABLE KEYS */;
INSERT INTO `capacity_settings` VALUES (1,'site-001','sku-001',1,4,'user-001','2026-05-20 13:27:18','2026-05-20 07:12:01'),(2,'site-001','sku-002',2,30,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(3,'site-001','sku-003',3,25,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(4,'site-001','sku-004',4,30,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(5,'site-001','sku-005',4,30,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(6,'site-001','sku-006',5,25,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(7,'site-001','sku-007',6,20,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(8,'site-001','sku-008',6,25,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(9,'site-002','sku-009',7,15,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(10,'site-002','sku-010',7,20,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(11,'site-002','sku-011',8,25,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(12,'site-002','sku-012',9,10,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(13,'site-002','sku-013',9,10,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(14,'site-002','sku-014',10,40,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(15,'site-002','sku-015',10,30,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(16,'site-002','sku-016',10,25,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(17,'site-002','sku-017',11,15,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(18,'site-002','sku-018',11,15,'user-001','2026-05-20 07:12:01','2026-05-20 07:12:01'),(23,'site-001','tmp-20763000001136',1,4,'17250156-a144-4302-bef4-1a5ba90785f8','2026-05-20 16:05:03','2026-05-20 16:05:03'),(24,'site-001','tmp-20753000091136',2,4,'17250156-a144-4302-bef4-1a5ba90785f8','2026-05-20 16:05:03','2026-05-20 16:05:03'),(25,'site-001','tmp-20763000091136',3,4,'17250156-a144-4302-bef4-1a5ba90785f8','2026-05-20 16:05:03','2026-05-20 16:05:03'),(26,'site-001','tmp-20763000033617',4,4,'17250156-a144-4302-bef4-1a5ba90785f8','2026-05-20 16:05:03','2026-05-20 16:05:03');
/*!40000 ALTER TABLE `capacity_settings` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `customers`
--

DROP TABLE IF EXISTS `customers`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `customers` (
  `customer_id` varchar(36) NOT NULL,
  `customer_name` varchar(100) NOT NULL,
  `is_active` tinyint(1) NOT NULL DEFAULT '1',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`customer_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `customers`
--

LOCK TABLES `customers` WRITE;
/*!40000 ALTER TABLE `customers` DISABLE KEYS */;
INSERT INTO `customers` VALUES ('C-1','DHL Korea',1,'2026-05-20 07:12:00','2026-05-20 07:12:00');
/*!40000 ALTER TABLE `customers` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `image_assets`
--

DROP TABLE IF EXISTS `image_assets`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `image_assets` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `site_id` varchar(36) NOT NULL,
  `asset_type` varchar(50) NOT NULL,
  `reference_id` varchar(100) NOT NULL,
  `s3_url` varchar(500) NOT NULL,
  `file_size_kb` int DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_reference` (`asset_type`,`reference_id`),
  KEY `site_id` (`site_id`),
  CONSTRAINT `image_assets_ibfk_1` FOREIGN KEY (`site_id`) REFERENCES `sites` (`site_id`)
) ENGINE=InnoDB AUTO_INCREMENT=162 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `image_assets`
--

LOCK TABLES `image_assets` WRITE;
/*!40000 ALTER TABLE `image_assets` DISABLE KEYS */;
INSERT INTO `image_assets` VALUES (1,'site-001','scan','1716200000001','scan-images/1716200000001/section1/frame1_seed01.jpg',85,'2026-05-17 07:12:01'),(2,'site-001','scan','1716300000001','scan-images/1716300000001/section2/frame1_seed02.jpg',92,'2026-05-19 07:12:01'),(3,'site-001','scan','1716400000001','scan-images/1716400000001/section4/frame1_seed03.jpg',105,'2026-05-19 07:12:01'),(4,'site-002','scan','1716500000002','scan-images/1716500000002/section9/frame1_seed05.jpg',110,'2026-05-19 07:12:01'),(5,'site-002','scan','1716600000001','scan-images/1716600000001/section10/frame1_seed04.jpg',88,'2026-05-19 07:12:01'),(6,'site-001','scan','1779261092156','scan-images/1779261092156/section1/frame1_4dbeaf173a474fffb85e6ac6962f1365.jpg',7271,'2026-05-20 07:12:42'),(7,'site-001','scan','1779261288296','scan-images/1779261288296/section1/frame1_9b9885f3850944a48b4b0f273fc7022c.jpg',6912,'2026-05-20 07:15:17'),(8,'site-001','scan','1779261288296','scan-images/1779261288296/section1/frame2_aa6d8ab3266f40cba9879530037ecc1b.jpg',7246,'2026-05-20 07:15:50'),(9,'site-001','scan','1779261288296','scan-images/1779261288296/section1/frame2_fd42884670414856afcfe86196129bb7.jpg',7246,'2026-05-20 07:15:52'),(10,'site-001','scan','1779262027275','scan-images/1779262027275/section1/frame1_29f6a73be2564bf6986c15985699321e.jpg',6973,'2026-05-20 07:27:41'),(11,'site-001','scan','1779262027275','scan-images/1779262027275/section1/frame2_5db2ee24adcc49ba8dfc42ed5f52ebda.jpg',6986,'2026-05-20 07:28:10'),(12,'site-001','scan','1779262027275','scan-images/1779262027275/section1/frame2_923c578507cd423e977b25a4ee05250c.jpg',6986,'2026-05-20 07:28:13'),(13,'site-001','scan','1779262027275','scan-images/1779262027275/section1/frame3_51f84b0e0a364479af316bd4fbb45b10.jpg',7251,'2026-05-20 07:28:34'),(14,'site-001','scan','1779262138120','scan-images/1779262138120/section1/frame1_a870ed6d00cf43349abca704e7ad3f69.jpg',7578,'2026-05-20 07:29:28'),(15,'site-001','scan','1779262262774','scan-images/1779262262774/section1/frame1_534e29b54185417cb4336624a6dd6600.jpg',6973,'2026-05-20 07:31:31'),(16,'site-001','scan','1779262262774','scan-images/1779262262774/section1/frame2_e5804b84d7684ea9b4aa9ed48c1434b5.jpg',7546,'2026-05-20 07:31:57'),(17,'site-001','scan','1779262262774','scan-images/1779262262774/section1/frame2_7010ed6c742345938f935caff11b1a26.jpg',7546,'2026-05-20 07:31:58'),(18,'site-001','scan','1779262262774','scan-images/1779262262774/section1/frame3_c5bb4d0d4e3c47c186401e753a4339d0.jpg',7420,'2026-05-20 07:32:19'),(19,'site-001','scan','1779262262774','scan-images/1779262262774/section1/frame4_c208d9be071c4b3795f9e05016651030.jpg',7252,'2026-05-20 07:32:45'),(20,'site-001','scan','1779262262774','scan-images/1779262262774/section1/frame5_eb4867d0b5c9416d9d6a3a26a49a67fb.jpg',7668,'2026-05-20 07:33:09'),(21,'site-001','scan','1779262262774','scan-images/1779262262774/section1/frame5_a60b5eddb4f3437983574056f0b803af.jpg',7668,'2026-05-20 07:33:11'),(22,'site-001','scan','1779262262774','scan-images/1779262262774/section1/frame6_51ec6be896eb41ce827e736fc7ab3cc7.jpg',7526,'2026-05-20 07:33:35'),(23,'site-001','scan','1779262480054','scan-images/1779262480054/section2/frame1_22c5188272934f04afd66f69100d3e50.jpg',7700,'2026-05-20 07:35:04'),(24,'site-001','scan','1779262480054','scan-images/1779262480054/section2/frame2_630842cbb1cb493480d9f9cd4d343ff6.jpg',7965,'2026-05-20 07:35:25'),(25,'site-001','scan','1779262563408','scan-images/1779262563408/section1/frame1_a1f29b0f9e9b4805900fb7c7f7c26f82.jpg',7469,'2026-05-20 07:36:32'),(26,'site-001','scan','1779262645139','scan-images/1779262645139/section2/frame1_fd51fc1249254c4cbe0596373707e9e7.jpg',7792,'2026-05-20 07:37:48'),(27,'site-001','scan','1779262781857','scan-images/1779262781857/section2/frame1_a37f68d5c1604857b9ae181f320fba04.jpg',6738,'2026-05-20 07:40:05'),(28,'site-001','scan','1779262781857','scan-images/1779262781857/section2/frame2_0e72c9dad3a4413a869a4f45f91cde82.jpg',7255,'2026-05-20 07:40:26'),(29,'site-001','scan','1779262781857','scan-images/1779262781857/section2/frame2_0cb7131cf0c34b18b8ebd483fc09c933.jpg',7255,'2026-05-20 07:40:28'),(30,'site-001','scan','1779262873094','scan-images/1779262873094/section1/frame1_593931da98f94f39a80179ea90ff1704.jpg',7246,'2026-05-20 07:41:41'),(31,'site-001','scan','1779262937932','scan-images/1779262937932/section1/frame1_72f6a2ea6a1c401b9caecb33fd81cf85.jpg',7078,'2026-05-20 07:42:47'),(32,'site-001','scan','1779262937932','scan-images/1779262937932/section1/frame2_dd751df4b94d47da8dcfe70954dc6796.jpg',7058,'2026-05-20 07:43:12'),(33,'site-001','scan','1779262937932','scan-images/1779262937932/section1/frame2_2910b05ce9b54d26ab466cf50cb86547.jpg',7058,'2026-05-20 07:43:16'),(34,'site-001','scan','1779262937932','scan-images/1779262937932/section1/frame3_e62659edb3e04720869662ce5d764492.jpg',7019,'2026-05-20 07:43:35'),(35,'site-001','scan','1779262937932','scan-images/1779262937932/section1/frame4_af0e7956b03d4bd5a7715d1d1847ffd7.jpg',6925,'2026-05-20 07:43:45'),(36,'site-001','scan','1779262937932','scan-images/1779262937932/section1/frame4_59e9297701cf4730a8d15bfa16cda5ac.jpg',6925,'2026-05-20 07:43:48'),(37,'site-001','scan','1779262937932','scan-images/1779262937932/section1/frame5_59ef668ccb224c7a94525ad7cd0824aa.jpg',7121,'2026-05-20 07:44:08'),(38,'site-001','scan','1779262937932','scan-images/1779262937932/section1/frame6_398a24626edc4e6a987efa4e309533dc.jpg',7037,'2026-05-20 07:44:34'),(39,'site-001','scan','1779262937932','scan-images/1779262937932/section1/frame6_c0e68078242f40148e6270788000a34f.jpg',7037,'2026-05-20 07:44:37'),(40,'site-001','scan','1779262937932','scan-images/1779262937932/section1/frame7_6cdbc006c2634dd8a6485c6307718357.jpg',6942,'2026-05-20 07:44:41'),(41,'site-001','scan','1779262937932','scan-images/1779262937932/section1/frame8_048d7d385fc04c69825c3ff25731d587.jpg',7030,'2026-05-20 07:45:05'),(42,'site-001','scan','1779262937932','scan-images/1779262937932/section1/frame8_8adb01a3c2de4f378a97067478f76faa.jpg',7030,'2026-05-20 07:45:08'),(43,'site-001','scan','1779262937932','scan-images/1779262937932/section1/frame9_81554a5326844784a380bf9e13e4bc98.jpg',7332,'2026-05-20 07:45:28'),(44,'site-001','scan','1779264345706','scan-images/1779264345706/section1/frame1_abe45a0d1c8c46d2bf1d3e829e2fae36.jpg',7241,'2026-05-20 08:06:17'),(45,'site-001','scan','1779264841339','scan-images/1779264841339/section1/frame1_b2f95dcb5ebc4371a8245ba49f9d5ee7.jpg',7024,'2026-05-20 08:14:30'),(46,'site-001','scan','1779264841339','scan-images/1779264841339/section1/frame2_c46fff8a642a42058dfdf46e10d067a7.jpg',6991,'2026-05-20 08:14:55'),(47,'site-001','scan','1779264841339','scan-images/1779264841339/section1/frame2_51e0af8b718a49328532b9347d1cced1.jpg',6991,'2026-05-20 08:14:57'),(48,'site-001','scan','1779264841339','scan-images/1779264841339/section1/frame3_9a8209ffab7c4bceb4dc67555f3417bc.jpg',7340,'2026-05-20 08:15:16'),(49,'site-001','scan','1779265026468','scan-images/1779265026468/section1/frame1_4eb774b6df8f45ccbb56c16cfec4ab51.jpg',7331,'2026-05-20 08:17:35'),(50,'site-001','scan','1779265137557','scan-images/1779265137557/section1/frame1_e5e0f1eaa8fa47ecbdb8ab7c89591060.jpg',7264,'2026-05-20 08:19:26'),(51,'site-001','scan','1779265215229','scan-images/1779265215229/section2/frame1_09ce92bdc3ba465ab7d9cb9ee2341f8d.jpg',7402,'2026-05-20 08:20:39'),(52,'site-001','scan','1779265380182','scan-images/1779265380182/section1/frame1_7d79fec78eb147dabf5f8f83784989fe.jpg',7240,'2026-05-20 08:23:29'),(53,'site-001','scan','1779265443725','scan-images/1779265443725/section1/frame1_d44faaace17e4cf3858ee1eece547431.jpg',7251,'2026-05-20 08:24:33'),(54,'site-001','scan','1779288487767','scan-images/1779288487767/section1/frame1_2e4bef660cba4f1e80c44d7ef1f51d28.jpg',6645,'2026-05-20 14:48:37'),(55,'site-001','scan','1779288487767','scan-images/1779288487767/section1/frame2_06457573a48c46bebd677b2ec158c701.jpg',6912,'2026-05-20 14:49:00'),(56,'site-001','scan','1779288487767','scan-images/1779288487767/section1/frame3_2c8975c4d9ae4eff87c720dd846f4997.jpg',6530,'2026-05-20 14:49:21'),(57,'site-001','scan','1779288681349','scan-images/1779288681349/section1/frame1_3299702f4e6340e48cf270ec04a83f56.jpg',7198,'2026-05-20 14:51:50'),(58,'site-001','scan','1779288681349','scan-images/1779288681349/section1/frame2_6c76de8142404f2c9b17e9c1df3e0444.jpg',7329,'2026-05-20 14:52:15'),(59,'site-001','scan','1779288681349','scan-images/1779288681349/section1/frame3_df427b924e55435e864149e99a1a81f0.jpg',7265,'2026-05-20 14:52:35'),(60,'site-001','scan','1779288774610','scan-images/1779288774610/section1/frame1_b7e6a19d21ec406494885a90ca914849.jpg',7100,'2026-05-20 14:53:24'),(61,'site-001','scan','1779288855657','scan-images/1779288855657/section1/frame1_69f11282bd2146e18a3bc10757dd7a26.jpg',7205,'2026-05-20 14:55:12'),(62,'site-001','scan','1779288935830','scan-images/1779288935830/section1/frame1_aba960ca17b64ad6ac74581e8a9a76d4.jpg',7098,'2026-05-20 14:55:56'),(63,'site-001','scan','1779288949225','scan-images/1779288949225/section1/frame1_f0ddbfd19b704dd0b2efcedb959f3597.jpg',6899,'2026-05-20 14:56:07'),(64,'site-001','scan','1779288935830','scan-images/1779288935830/section1/frame2_a7cdedf4c36a4898af7a297ef65246d5.jpg',6942,'2026-05-20 14:56:21'),(65,'site-001','scan','1779288963496','scan-images/1779288963496/section1/frame1_81f058d26f3e42658e4b6b609b9fd7bb.jpg',6886,'2026-05-20 14:56:24'),(66,'site-001','scan','1779288935830','scan-images/1779288935830/section1/frame2_0a8fa9a99ad74426bc81b24b0d347cbc.jpg',6942,'2026-05-20 14:56:25'),(67,'site-001','scan','1779288949225','scan-images/1779288949225/section1/frame2_d2f2b570942e4b14a5138fc42734ac85.jpg',6893,'2026-05-20 14:56:34'),(68,'site-001','scan','1779288949225','scan-images/1779288949225/section1/frame2_16e204499ca24a73955400c9ac14c885.jpg',6893,'2026-05-20 14:56:37'),(69,'site-001','scan','1779288963496','scan-images/1779288963496/section1/frame2_ae21144d5e3441c1b28829e430833838.jpg',7066,'2026-05-20 14:56:44'),(70,'site-001','scan','1779288963496','scan-images/1779288963496/section1/frame2_e17eefce63154db9a86db97b4aef9329.jpg',7066,'2026-05-20 14:56:46'),(71,'site-001','scan','1779288949225','scan-images/1779288949225/section1/frame3_6ee8edaf68ec4c0eafcbe77aff0ace3f.jpg',7546,'2026-05-20 14:56:57'),(72,'site-001','scan','1779288963496','scan-images/1779288963496/section1/frame3_414ddd50519d42ebb59f02ebcf7a6e8e.jpg',7268,'2026-05-20 14:57:03'),(73,'site-001','scan','1779289013341','scan-images/1779289013341/section1/frame1_76abc015b60743f4be0d05f10c6e8731.jpg',7490,'2026-05-20 14:57:07'),(74,'site-001','scan','1779289013341','scan-images/1779289013341/section1/frame2_7a58bacd94b54edca9c1388b78077eb0.jpg',6220,'2026-05-20 14:57:31'),(75,'site-001','scan','1779289085341','scan-images/1779289085341/section1/frame1_fc58298b65504444b568292121298cd1.jpg',6660,'2026-05-20 14:59:10'),(76,'site-001','scan','1779289139157','scan-images/1779289139157/section1/frame1_ae84860443f04833bd745f2cb53a61af.jpg',6876,'2026-05-20 14:59:12'),(77,'site-001','scan','1779289194266','scan-images/1779289194266/section1/frame1_01e6d3b7226b44ad972068184e7ffd82.jpg',6823,'2026-05-20 15:00:23'),(78,'site-001','scan','1779289194266','scan-images/1779289194266/section1/frame2_3e9f4c6b575746ebbe378cb26b4441a2.jpg',7097,'2026-05-20 15:00:48'),(79,'site-001','scan','1779289194266','scan-images/1779289194266/section1/frame2_49fdd305d18843d186dd718c493a4e55.jpg',7097,'2026-05-20 15:00:51'),(80,'site-001','scan','1779289339282','scan-images/1779289339282/section1/frame1_3bbe8cacd76e42f8b5a40954d553bdcc.jpg',7230,'2026-05-20 15:02:48'),(81,'site-001','scan','1779289492662','scan-images/1779289492662/section1/frame1_a5dd3c1bba3b4c14a5c429d75a605628.jpg',6536,'2026-05-20 15:05:21'),(82,'site-001','scan','1779289492662','scan-images/1779289492662/section1/frame2_bc692404282d44dfbed08606e939ddfc.jpg',6573,'2026-05-20 15:05:44'),(83,'site-001','scan','1779289492662','scan-images/1779289492662/section1/frame3_ca7f9353dfac485b836a518a68ca1865.jpg',6776,'2026-05-20 15:06:06'),(84,'site-001','scan','1779289652799','scan-images/1779289652799/section1/frame1_d7625cc3d5fe405e9f14d67374db93d3.jpg',6524,'2026-05-20 15:08:02'),(85,'site-001','scan','1779289652799','scan-images/1779289652799/section1/frame2_0e932f85c41442e0b37435fb0f8e6756.jpg',6712,'2026-05-20 15:08:22'),(86,'site-001','scan','1779289652799','scan-images/1779289652799/section1/frame3_5c57eac3c21148c6be4420ed6d0dc371.jpg',6648,'2026-05-20 15:08:42'),(87,'site-001','scan','1779289808973','scan-images/1779289808973/section1/frame1_a56c3b051d8e4e0f834c41d1068d7efa.jpg',6513,'2026-05-20 15:10:36'),(88,'site-001','scan','1779289808973','scan-images/1779289808973/section1/frame2_f96b2c3f34324af4bbd16e996287f878.jpg',6694,'2026-05-20 15:10:53'),(89,'site-001','scan','1779289808973','scan-images/1779289808973/section1/frame3_36056934b0df47589e49a387630de382.jpg',6741,'2026-05-20 15:11:11'),(90,'site-001','scan','1779289907317','scan-images/1779289907317/section1/frame1_80ef3fa523e841f7815fbf56d702bca1.jpg',6720,'2026-05-20 15:12:14'),(91,'site-001','scan','1779289907317','scan-images/1779289907317/section1/frame2_bf36cefa97b8430e96f8ccd2211b89e2.jpg',6705,'2026-05-20 15:12:31'),(92,'site-001','scan','1779289907317','scan-images/1779289907317/section1/frame3_176e0f2f46484f0eaf5a358047a3385a.jpg',5680,'2026-05-20 15:12:48'),(93,'site-001','scan','1779289973953','scan-images/1779289973953/section1/frame1_3228952516224846b8626226cee24c6c.jpg',6659,'2026-05-20 15:13:21'),(94,'site-001','scan','1779289973953','scan-images/1779289973953/section1/frame2_a59d761bc28f4e97aa03d1b7860c4f6d.jpg',6705,'2026-05-20 15:13:34'),(95,'site-001','scan','1779289973953','scan-images/1779289973953/section1/frame3_f1edacce24bd449380b6e91887015ba4.jpg',6831,'2026-05-20 15:13:47'),(96,'site-001','scan','1779290016436','scan-images/1779290016436/section1/frame1_eeea26f5bf394b53a1bf1078af20d413.jpg',6684,'2026-05-20 15:14:00'),(97,'site-001','scan','1779290016436','scan-images/1779290016436/section1/frame2_06ad069627244a37acea34483523a35f.jpg',6580,'2026-05-20 15:14:13'),(98,'site-001','scan','1779290016436','scan-images/1779290016436/section1/frame3_bdce89243638493e9fae123c6e057371.jpg',7116,'2026-05-20 15:14:29'),(99,'site-001','scan','1779290037200','scan-images/1779290037200/section1/frame1_d3f151d92f3c4b65aeb05b02c4851506.jpg',6775,'2026-05-20 15:15:29'),(100,'site-001','scan','1779290037200','scan-images/1779290037200/section1/frame2_7221fd4f4586466c9c019ab62c6648a0.jpg',6662,'2026-05-20 15:15:47'),(101,'site-001','scan','1779290037200','scan-images/1779290037200/section1/frame3_bd6f0b9e826844a1a34d306a2e435a15.jpg',6749,'2026-05-20 15:16:08'),(102,'site-001','scan','1779290571554','scan-images/1779290571554/section1/frame1_ad340694fdc044e28f409ba82e3e5175.jpg',6726,'2026-05-20 15:23:23'),(103,'site-001','scan','1779290571554','scan-images/1779290571554/section1/frame2_230b4186d56b438eb0ad8041d09b6604.jpg',6911,'2026-05-20 15:23:40'),(104,'site-001','scan','1779290730419','scan-images/1779290730419/section1/frame1_6b305cec081f4e60b6d747f3c1862437.jpg',6788,'2026-05-20 15:25:56'),(105,'site-001','scan','1779290730419','scan-images/1779290730419/section1/frame2_bce3d20ebff645de93f09d9a2634b775.jpg',6998,'2026-05-20 15:26:14'),(106,'site-001','scan','1779290867313','scan-images/1779290867313/section1/frame1_2d8a8aa822234d76a7a79ec6365b1ccd.jpg',6792,'2026-05-20 15:28:13'),(107,'site-001','scan','1779290867313','scan-images/1779290867313/section1/frame2_c46911d3cc47473c8fec69c9564171e2.jpg',7078,'2026-05-20 15:28:30'),(108,'site-001','scan','1779290949187','scan-images/1779290949187/section1/frame1_c10600ee5e4a4c989ce39a216218f549.jpg',6789,'2026-05-20 15:29:35'),(109,'site-001','scan','1779290949187','scan-images/1779290949187/section1/frame2_340fa70f756b432e9119d96a1052372f.jpg',7040,'2026-05-20 15:29:52'),(110,'site-001','scan','1779291035045','scan-images/1779291035045/section1/frame1_a1026ab0bb0e4a1eb08f5525919c7c80.jpg',6871,'2026-05-20 15:31:01'),(111,'site-001','scan','1779291120876','scan-images/1779291120876/section1/frame1_989a4589439945fbae2073faeacf8cf1.jpg',6793,'2026-05-20 15:32:27'),(112,'site-001','scan','1779291133775','scan-images/1779291133775/section1/frame1_063452f2856e4f10bfb772e245493dac.jpg',6915,'2026-05-20 15:32:29'),(113,'site-001','scan','1779291133775','scan-images/1779291133775/section1/frame2_0887a73ea62246ffab009f735e60634e.jpg',7040,'2026-05-20 15:32:41'),(114,'site-001','scan','1779291120876','scan-images/1779291120876/section1/frame2_59ab24d4592b4111bc8b6c6930eb092d.jpg',7044,'2026-05-20 15:32:44'),(115,'site-001','scan','1779291120876','scan-images/1779291120876/section1/frame3_2104b9c55593479a8fc5cbf454625ba0.jpg',7152,'2026-05-20 15:33:01'),(116,'site-001','scan','1779292190064','scan-images/1779292190064/section1/frame1_57cb4c65288745a0ba748e9ea4e8120e.jpg',7365,'2026-05-20 15:50:16'),(117,'site-001','scan','1779293243882','scan-images/1779293243882/section1/frame1_c882459e35d9492492862ef25ad14073.jpg',7132,'2026-05-20 16:07:50'),(118,'site-001','scan','1779293312384','scan-images/1779293312384/section1/frame1_840db47e529945bbb9d5c7a241adda75.jpg',6987,'2026-05-20 16:08:58'),(119,'site-001','scan','1779293312384','scan-images/1779293312384/section1/frame2_33462924040e403191b8f36c4c7414a4.jpg',7112,'2026-05-20 16:09:18'),(120,'site-001','scan','1779293312384','scan-images/1779293312384/section1/frame3_0bbd6ec94802404caef96580c3df9ee8.jpg',6951,'2026-05-20 16:09:37'),(121,'site-001','scan','1779293368896','scan-images/1779293368896/section1/frame1_0075729bbf5549d5bd24bed808f61d8e.jpg',4888,'2026-05-20 16:09:48'),(122,'site-001','scan','1779293368896','scan-images/1779293368896/section1/frame2_52f16f1e88c74dd39c35956545c3eec7.jpg',7324,'2026-05-20 16:10:02'),(123,'site-001','scan','1779293525875','scan-images/1779293525875/section1/frame1_b7e0a0593248487bb81d1a9c29983300.jpg',7349,'2026-05-20 16:12:32'),(124,'site-001','scan','1779293620713','scan-images/1779293620713/section1/frame1_a6cdc42bd2294e37b1be426c1b74a0d2.jpg',7423,'2026-05-20 16:14:06'),(125,'site-001','scan','1779293772751','scan-images/1779293772751/section1/frame1_2b40e03424c14d87ac82a19d086ca2f9.jpg',7256,'2026-05-20 16:16:39'),(126,'site-001','scan','1779293848093','scan-images/1779293848093/section1/frame1_58c5f164ba734f2d9de0686093dcc53d.jpg',7410,'2026-05-20 16:17:54'),(127,'site-001','scan','1779293952852','scan-images/1779293952852/section1/frame1_3545f20fb9f740299187882a1ee11fd6.jpg',7247,'2026-05-20 16:19:39'),(128,'site-001','scan','1779293952852','scan-images/1779293952852/section1/frame2_a694e906f48f4e0998069ace2c775106.jpg',7375,'2026-05-20 16:19:59'),(129,'site-001','scan','1779294129411','scan-images/1779294129411/section1/frame1_ec16a85b3c9447c2a3cf5fcfbff9a420.jpg',7402,'2026-05-20 16:22:35'),(130,'site-001','scan','1779295764081','scan-images/1779295764081/section1/frame1_3eb832f007d74b4982e7151be332ea8b.jpg',7253,'2026-05-20 16:49:50'),(131,'site-001','scan','1779295838175','scan-images/1779295838175/section1/frame1_5eebe13d72aa4d81bc3123fa3a8331b9.jpg',7394,'2026-05-20 16:51:04'),(132,'site-001','scan','1779295915554','scan-images/1779295915554/section1/frame1_06fbbea9648f42eeae982f7c6388b81c.jpg',7263,'2026-05-20 16:52:21'),(133,'site-001','scan','1779296077636','scan-images/1779296077636/section1/frame1_2d9c9aa093ad4b5da9fa80f1227eb433.jpg',7373,'2026-05-20 16:55:36'),(134,'site-001','scan','1779296129673','scan-images/1779296129673/section1/frame1_ba9e5f37054144dc9d516a85bde71847.jpg',6316,'2026-05-20 16:55:43'),(135,'site-001','scan','1779297064095','scan-images/1779297064095/section1/frame1_57d0143c4d8844f48e947b739394fa9b.jpg',7199,'2026-05-20 17:11:30'),(136,'site-001','scan','1779297127561','scan-images/1779297127561/section1/frame1_9c3929a837714f73a579f92e2c6e0df3.jpg',7373,'2026-05-20 17:12:40'),(137,'site-001','scan','1779297645566','scan-images/1779297645566/section1/frame1_c90a508a2a5045d0b6e5a08ba28311eb.jpg',7375,'2026-05-20 17:21:11'),(138,'site-001','scan','1779297667408','scan-images/1779297667408/section1/frame1_e590e529e11648c8a6f1bdafcafbb336.jpg',7402,'2026-05-20 17:21:34'),(139,'site-001','scan','1779297698612','scan-images/1779297698612/section1/frame1_8943f1a20ab84c08976f7734ea0492f9.jpg',7419,'2026-05-20 17:21:52'),(140,'site-001','scan','1779299120258','scan-images/1779299120258/section1/frame1_01fb97dc4b9e48e796fac90a50afb95a.jpg',7382,'2026-05-20 17:45:46'),(141,'site-001','scan','1779302866489','scan-images/1779302866489/section1/frame1_ea67f5b541c44579ba21a2a4db11070a.jpg',7468,'2026-05-20 18:48:12'),(142,'site-001','scan','1779306624519','scan-images/1779306624519/section1/frame1_62298af3814a48ac9a7a71dfedd3537c.jpg',7211,'2026-05-20 19:50:47'),(143,'site-001','scan','1779306767471','scan-images/1779306767471/section1/frame1_6c44695340d143d9b2ac17a69e5b45cd.jpg',7210,'2026-05-20 19:53:14'),(144,'site-001','scan','1779306887678','scan-images/1779306887678/section1/frame1_f8a22f3281d24782aa543ee3da813357.jpg',7411,'2026-05-20 19:55:14'),(145,'site-001','scan','1779307054152','scan-images/1779307054152/section1/frame1_5bb3fb2f21f94fc7a97bbd749683783d.jpg',7249,'2026-05-20 19:58:00'),(146,'site-001','scan','1779307145221','scan-images/1779307145221/section1/frame1_88e0d6406dc24e448e36e06d52c777a7.jpg',7365,'2026-05-20 19:59:31'),(147,'site-001','scan','1779307459260','scan-images/1779307459260/section1/frame1_4914f501bdd044dc97a1b9220baadd61.jpg',7253,'2026-05-20 20:04:45'),(148,'site-001','scan','1779307572825','scan-images/1779307572825/section1/frame1_ae2744d22ff6416da4d9982e9f90adf9.jpg',7446,'2026-05-20 20:06:39'),(149,'site-001','scan','1779307794596','scan-images/1779307794596/section1/frame1_ba6dc16695cd41dca5afce4c3e61e050.jpg',7183,'2026-05-20 20:10:22'),(150,'site-001','scan','1779307882718','scan-images/1779307882718/section1/frame1_08e2de9606314de2ab557842473a1028.jpg',7423,'2026-05-20 20:11:49'),(151,'site-001','scan','1779308064633','scan-images/1779308064633/section1/frame1_9406028f89854599a98f053ad8d26296.jpg',7246,'2026-05-20 20:14:51'),(152,'site-001','scan','1779308146690','scan-images/1779308146690/section1/frame1_87dcdd61b4884d27b38789b827ee5ba5.jpg',7413,'2026-05-20 20:16:13'),(153,'site-001','scan','1779308323811','scan-images/1779308323811/section1/frame1_6e9d0172ea63414987a56c8c9fdff179.jpg',7217,'2026-05-20 20:19:10'),(154,'site-001','scan','1779308406176','scan-images/1779308406176/section1/frame1_8ef12e6b66654436ba0b9563386eebf3.jpg',7421,'2026-05-20 20:20:32'),(155,'site-001','scan','1779319702722','scan-images/1779319702722/section1/frame1_35f7fc4778324c359881b8dbaa9ff031.jpg',7259,'2026-05-20 23:29:22'),(156,'site-001','scan','1779319740446','scan-images/1779319740446/section1/frame1_1a93dd786d1d4d3c81e1f4527d0168f4.jpg',7200,'2026-05-20 23:29:23'),(157,'site-001','scan','1779319960292','scan-images/1779319960292/section1/frame1_3dbcd025825c438ea9e7d5c29a9d75fc.jpg',7377,'2026-05-20 23:33:09'),(158,'site-001','scan','1779320017102','scan-images/1779320017102/section2/frame1_5d82e1f32dff44a183d488f671d9ee0b.jpg',7379,'2026-05-20 23:34:01'),(159,'site-001','scan','1779320076816','scan-images/1779320076816/section1/frame1_a78858c7f0e04cd5adc36bb2426a7c94.jpg',7368,'2026-05-20 23:35:06'),(160,'site-001','scan','1779320509502','scan-images/1779320509502/section1/frame1_28740371eef443e7b943bfea16128254.jpg',7305,'2026-05-20 23:42:18'),(161,'site-001','scan','1779320631128','scan-images/1779320631128/section1/frame1_8e5715b024bb4a0a86bde4031f749828.jpg',7340,'2026-05-20 23:44:20');
/*!40000 ALTER TABLE `image_assets` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `kpi_snapshots`
--

DROP TABLE IF EXISTS `kpi_snapshots`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `kpi_snapshots` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `site_id` varchar(36) NOT NULL,
  `snapshot_date` date NOT NULL,
  `inventory_accuracy` decimal(5,2) DEFAULT NULL,
  `fefo_compliance` decimal(5,2) DEFAULT NULL,
  `ocr_success_rate` decimal(5,2) DEFAULT NULL,
  `detection_accuracy` decimal(5,2) DEFAULT NULL,
  `false_positive_rate` decimal(5,2) DEFAULT NULL,
  `total_picking` int DEFAULT NULL,
  `total_replenishment` int DEFAULT NULL,
  `fefo_violation_count` int DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_site_date` (`site_id`,`snapshot_date`),
  CONSTRAINT `kpi_snapshots_ibfk_1` FOREIGN KEY (`site_id`) REFERENCES `sites` (`site_id`)
) ENGINE=InnoDB AUTO_INCREMENT=61 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `kpi_snapshots`
--

LOCK TABLES `kpi_snapshots` WRITE;
/*!40000 ALTER TABLE `kpi_snapshots` DISABLE KEYS */;
INSERT INTO `kpi_snapshots` VALUES (1,'site-001','2026-04-22',96.20,97.50,92.30,94.80,2.10,85,12,2,'2026-05-20 07:12:01'),(2,'site-001','2026-04-23',96.40,97.80,92.50,95.00,2.00,82,15,1,'2026-05-20 07:12:01'),(3,'site-001','2026-04-24',96.50,98.00,92.80,95.20,1.90,90,18,1,'2026-05-20 07:12:01'),(4,'site-001','2026-04-25',96.80,98.20,93.10,95.40,1.80,78,10,2,'2026-05-20 07:12:01'),(5,'site-001','2026-04-26',97.00,98.40,93.40,95.60,1.70,72,8,1,'2026-05-20 07:12:01'),(6,'site-001','2026-04-27',97.10,98.50,93.50,95.80,1.60,88,14,1,'2026-05-20 07:12:01'),(7,'site-001','2026-04-28',97.20,98.60,93.70,96.00,1.50,92,16,2,'2026-05-20 07:12:01'),(8,'site-001','2026-04-29',97.30,98.70,93.80,96.20,1.50,85,11,1,'2026-05-20 07:12:01'),(9,'site-001','2026-04-30',97.40,98.80,94.00,96.40,1.40,80,12,1,'2026-05-20 07:12:01'),(10,'site-001','2026-05-01',97.50,98.90,94.20,96.50,1.40,76,9,1,'2026-05-20 07:12:01'),(11,'site-001','2026-05-02',97.60,99.00,94.50,96.70,1.30,82,13,0,'2026-05-20 07:12:01'),(12,'site-001','2026-05-03',97.50,99.00,94.30,96.60,1.30,68,7,1,'2026-05-20 07:12:01'),(13,'site-001','2026-05-04',97.40,98.90,94.10,96.50,1.40,72,8,1,'2026-05-20 07:12:01'),(14,'site-001','2026-05-05',97.60,99.10,94.60,96.80,1.30,90,14,0,'2026-05-20 07:12:01'),(15,'site-001','2026-05-06',97.70,99.20,94.80,96.90,1.20,88,16,1,'2026-05-20 07:12:01'),(16,'site-001','2026-05-07',97.80,99.20,95.00,97.00,1.20,85,12,0,'2026-05-20 07:12:01'),(17,'site-001','2026-05-08',97.90,99.30,95.20,97.10,1.10,82,11,1,'2026-05-20 07:12:01'),(18,'site-001','2026-05-09',97.80,99.30,95.10,97.00,1.10,78,10,1,'2026-05-20 07:12:01'),(19,'site-001','2026-05-10',97.90,99.40,95.30,97.10,1.10,74,9,0,'2026-05-20 07:12:01'),(20,'site-001','2026-05-11',98.00,99.40,95.50,97.20,1.00,86,13,0,'2026-05-20 07:12:01'),(21,'site-001','2026-05-12',98.10,99.50,95.70,97.30,1.00,92,17,1,'2026-05-20 07:12:01'),(22,'site-001','2026-05-13',98.20,99.50,95.80,97.40,0.95,88,14,0,'2026-05-20 07:12:01'),(23,'site-001','2026-05-14',98.20,99.50,95.90,97.40,0.95,85,12,1,'2026-05-20 07:12:01'),(24,'site-001','2026-05-15',98.30,99.60,96.00,97.50,0.90,80,11,0,'2026-05-20 07:12:01'),(25,'site-001','2026-05-16',98.20,99.50,95.80,97.40,0.95,72,8,0,'2026-05-20 07:12:01'),(26,'site-001','2026-05-17',98.30,99.60,96.10,97.50,0.90,78,10,1,'2026-05-20 07:12:01'),(27,'site-001','2026-05-18',98.40,99.60,96.30,97.60,0.85,82,13,0,'2026-05-20 07:12:01'),(28,'site-001','2026-05-19',98.40,99.70,96.40,97.70,0.85,88,14,0,'2026-05-20 07:12:01'),(29,'site-001','2026-05-20',98.50,99.70,96.50,97.70,0.80,90,15,0,'2026-05-20 07:12:01'),(30,'site-001','2026-05-21',98.50,99.70,96.50,97.80,0.80,85,12,1,'2026-05-20 07:12:01'),(31,'site-002','2026-04-22',92.50,95.20,88.40,91.60,3.50,125,22,4,'2026-05-20 07:12:01'),(32,'site-002','2026-04-23',92.80,95.40,88.60,91.80,3.40,130,25,3,'2026-05-20 07:12:01'),(33,'site-002','2026-04-24',93.00,95.60,88.80,92.00,3.30,128,20,3,'2026-05-20 07:12:01'),(34,'site-002','2026-04-25',93.20,95.80,89.00,92.20,3.20,122,18,4,'2026-05-20 07:12:01'),(35,'site-002','2026-04-26',93.40,96.00,89.20,92.40,3.10,110,15,2,'2026-05-20 07:12:01'),(36,'site-002','2026-04-27',93.50,96.10,89.40,92.60,3.00,132,24,3,'2026-05-20 07:12:01'),(37,'site-002','2026-04-28',93.70,96.20,89.60,92.80,2.90,135,26,2,'2026-05-20 07:12:01'),(38,'site-002','2026-04-29',93.80,96.30,89.80,93.00,2.80,128,22,3,'2026-05-20 07:12:01'),(39,'site-002','2026-04-30',94.00,96.50,90.00,93.20,2.70,130,23,2,'2026-05-20 07:12:01'),(40,'site-002','2026-05-01',94.10,96.60,90.20,93.40,2.70,122,19,2,'2026-05-20 07:12:01'),(41,'site-002','2026-05-02',94.30,96.80,90.50,93.60,2.60,125,20,1,'2026-05-20 07:12:01'),(42,'site-002','2026-05-03',94.20,96.70,90.30,93.50,2.70,108,14,3,'2026-05-20 07:12:01'),(43,'site-002','2026-05-04',94.40,96.90,90.60,93.70,2.60,115,17,2,'2026-05-20 07:12:01'),(44,'site-002','2026-05-05',94.50,97.00,90.80,93.80,2.50,132,25,1,'2026-05-20 07:12:01'),(45,'site-002','2026-05-06',94.70,97.20,91.00,94.00,2.40,138,28,2,'2026-05-20 07:12:01'),(46,'site-002','2026-05-07',94.80,97.30,91.20,94.20,2.30,130,22,1,'2026-05-20 07:12:01'),(47,'site-002','2026-05-08',95.00,97.40,91.40,94.40,2.20,128,21,2,'2026-05-20 07:12:01'),(48,'site-002','2026-05-09',95.10,97.50,91.50,94.50,2.20,122,19,1,'2026-05-20 07:12:01'),(49,'site-002','2026-05-10',95.20,97.60,91.70,94.60,2.10,118,17,1,'2026-05-20 07:12:01'),(50,'site-002','2026-05-11',95.30,97.70,91.90,94.70,2.00,132,24,0,'2026-05-20 07:12:01'),(51,'site-002','2026-05-12',95.40,97.80,92.00,94.80,2.00,140,28,1,'2026-05-20 07:12:01'),(52,'site-002','2026-05-13',95.50,97.90,92.20,94.90,1.90,135,26,0,'2026-05-20 07:12:01'),(53,'site-002','2026-05-14',95.60,98.00,92.30,95.00,1.90,130,23,1,'2026-05-20 07:12:01'),(54,'site-002','2026-05-15',95.70,98.10,92.50,95.10,1.80,125,20,0,'2026-05-20 07:12:01'),(55,'site-002','2026-05-16',95.50,98.00,92.20,94.90,1.90,112,16,1,'2026-05-20 07:12:01'),(56,'site-002','2026-05-17',95.70,98.10,92.50,95.10,1.80,122,19,0,'2026-05-20 07:12:01'),(57,'site-002','2026-05-18',95.80,98.20,92.70,95.20,1.70,128,22,1,'2026-05-20 07:12:01'),(58,'site-002','2026-05-19',95.90,98.30,92.80,95.30,1.70,135,26,0,'2026-05-20 07:12:01'),(59,'site-002','2026-05-20',96.00,98.40,93.00,95.40,1.60,138,28,0,'2026-05-20 07:12:01'),(60,'site-002','2026-05-21',96.10,98.40,93.10,95.50,1.60,132,25,1,'2026-05-20 07:12:01');
/*!40000 ALTER TABLE `kpi_snapshots` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `monthly_consumption`
--

DROP TABLE IF EXISTS `monthly_consumption`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `monthly_consumption` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `site_id` varchar(36) NOT NULL,
  `sku_id` varchar(36) NOT NULL,
  `year` smallint NOT NULL,
  `month` tinyint NOT NULL,
  `total_qty` int NOT NULL DEFAULT '0',
  `picking_count` int NOT NULL DEFAULT '0',
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_site_sku_ym` (`site_id`,`sku_id`,`year`,`month`),
  KEY `sku_id` (`sku_id`),
  CONSTRAINT `monthly_consumption_ibfk_1` FOREIGN KEY (`site_id`) REFERENCES `sites` (`site_id`),
  CONSTRAINT `monthly_consumption_ibfk_2` FOREIGN KEY (`sku_id`) REFERENCES `skus` (`sku_id`)
) ENGINE=InnoDB AUTO_INCREMENT=109 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `monthly_consumption`
--

LOCK TABLES `monthly_consumption` WRITE;
/*!40000 ALTER TABLE `monthly_consumption` DISABLE KEYS */;
INSERT INTO `monthly_consumption` VALUES (1,'site-001','sku-001',2025,12,85,17,'2026-05-20 07:12:01'),(2,'site-001','sku-001',2026,1,92,19,'2026-05-20 07:12:01'),(3,'site-001','sku-001',2026,2,78,16,'2026-05-20 07:12:01'),(4,'site-001','sku-001',2026,3,68,14,'2026-05-20 07:12:01'),(5,'site-001','sku-001',2026,4,62,12,'2026-05-20 07:12:01'),(6,'site-001','sku-001',2026,5,58,11,'2026-05-20 07:12:01'),(7,'site-001','sku-002',2025,12,120,24,'2026-05-20 07:12:01'),(8,'site-001','sku-002',2026,1,125,25,'2026-05-20 07:12:01'),(9,'site-001','sku-002',2026,2,118,23,'2026-05-20 07:12:01'),(10,'site-001','sku-002',2026,3,122,24,'2026-05-20 07:12:01'),(11,'site-001','sku-002',2026,4,130,26,'2026-05-20 07:12:01'),(12,'site-001','sku-002',2026,5,128,25,'2026-05-20 07:12:01'),(13,'site-001','sku-003',2025,12,95,19,'2026-05-20 07:12:01'),(14,'site-001','sku-003',2026,1,98,20,'2026-05-20 07:12:01'),(15,'site-001','sku-003',2026,2,102,20,'2026-05-20 07:12:01'),(16,'site-001','sku-003',2026,3,100,20,'2026-05-20 07:12:01'),(17,'site-001','sku-003',2026,4,105,21,'2026-05-20 07:12:01'),(18,'site-001','sku-003',2026,5,108,22,'2026-05-20 07:12:01'),(19,'site-001','sku-004',2025,12,72,18,'2026-05-20 07:12:01'),(20,'site-001','sku-004',2026,1,88,22,'2026-05-20 07:12:01'),(21,'site-001','sku-004',2026,2,65,16,'2026-05-20 07:12:01'),(22,'site-001','sku-004',2026,3,45,11,'2026-05-20 07:12:01'),(23,'site-001','sku-004',2026,4,38,9,'2026-05-20 07:12:01'),(24,'site-001','sku-004',2026,5,42,10,'2026-05-20 07:12:01'),(25,'site-001','sku-005',2025,12,110,28,'2026-05-20 07:12:01'),(26,'site-001','sku-005',2026,1,135,34,'2026-05-20 07:12:01'),(27,'site-001','sku-005',2026,2,95,24,'2026-05-20 07:12:01'),(28,'site-001','sku-005',2026,3,68,17,'2026-05-20 07:12:01'),(29,'site-001','sku-005',2026,4,55,14,'2026-05-20 07:12:01'),(30,'site-001','sku-005',2026,5,62,15,'2026-05-20 07:12:01'),(31,'site-001','sku-006',2025,12,55,14,'2026-05-20 07:12:01'),(32,'site-001','sku-006',2026,1,62,15,'2026-05-20 07:12:01'),(33,'site-001','sku-006',2026,2,48,12,'2026-05-20 07:12:01'),(34,'site-001','sku-006',2026,3,52,13,'2026-05-20 07:12:01'),(35,'site-001','sku-006',2026,4,58,14,'2026-05-20 07:12:01'),(36,'site-001','sku-006',2026,5,60,15,'2026-05-20 07:12:01'),(37,'site-001','sku-007',2025,12,40,10,'2026-05-20 07:12:01'),(38,'site-001','sku-007',2026,1,42,10,'2026-05-20 07:12:01'),(39,'site-001','sku-007',2026,2,45,11,'2026-05-20 07:12:01'),(40,'site-001','sku-007',2026,3,48,12,'2026-05-20 07:12:01'),(41,'site-001','sku-007',2026,4,50,12,'2026-05-20 07:12:01'),(42,'site-001','sku-007',2026,5,52,13,'2026-05-20 07:12:01'),(43,'site-001','sku-008',2025,12,32,8,'2026-05-20 07:12:01'),(44,'site-001','sku-008',2026,1,28,7,'2026-05-20 07:12:01'),(45,'site-001','sku-008',2026,2,42,11,'2026-05-20 07:12:01'),(46,'site-001','sku-008',2026,3,85,21,'2026-05-20 07:12:01'),(47,'site-001','sku-008',2026,4,105,26,'2026-05-20 07:12:01'),(48,'site-001','sku-008',2026,5,98,24,'2026-05-20 07:12:01'),(49,'site-002','sku-009',2025,12,60,15,'2026-05-20 07:12:01'),(50,'site-002','sku-009',2026,1,72,18,'2026-05-20 07:12:01'),(51,'site-002','sku-009',2026,2,55,14,'2026-05-20 07:12:01'),(52,'site-002','sku-009',2026,3,35,9,'2026-05-20 07:12:01'),(53,'site-002','sku-009',2026,4,28,7,'2026-05-20 07:12:01'),(54,'site-002','sku-009',2026,5,32,8,'2026-05-20 07:12:01'),(55,'site-002','sku-010',2025,12,85,21,'2026-05-20 07:12:01'),(56,'site-002','sku-010',2026,1,102,25,'2026-05-20 07:12:01'),(57,'site-002','sku-010',2026,2,78,19,'2026-05-20 07:12:01'),(58,'site-002','sku-010',2026,3,48,12,'2026-05-20 07:12:01'),(59,'site-002','sku-010',2026,4,40,10,'2026-05-20 07:12:01'),(60,'site-002','sku-010',2026,5,45,11,'2026-05-20 07:12:01'),(61,'site-002','sku-011',2025,12,68,17,'2026-05-20 07:12:01'),(62,'site-002','sku-011',2026,1,72,18,'2026-05-20 07:12:01'),(63,'site-002','sku-011',2026,2,65,16,'2026-05-20 07:12:01'),(64,'site-002','sku-011',2026,3,70,17,'2026-05-20 07:12:01'),(65,'site-002','sku-011',2026,4,75,18,'2026-05-20 07:12:01'),(66,'site-002','sku-011',2026,5,78,19,'2026-05-20 07:12:01'),(67,'site-002','sku-012',2025,12,25,8,'2026-05-20 07:12:01'),(68,'site-002','sku-012',2026,1,28,9,'2026-05-20 07:12:01'),(69,'site-002','sku-012',2026,2,22,7,'2026-05-20 07:12:01'),(70,'site-002','sku-012',2026,3,28,9,'2026-05-20 07:12:01'),(71,'site-002','sku-012',2026,4,35,11,'2026-05-20 07:12:01'),(72,'site-002','sku-012',2026,5,38,12,'2026-05-20 07:12:01'),(73,'site-002','sku-013',2025,12,18,6,'2026-05-20 07:12:01'),(74,'site-002','sku-013',2026,1,22,7,'2026-05-20 07:12:01'),(75,'site-002','sku-013',2026,2,20,7,'2026-05-20 07:12:01'),(76,'site-002','sku-013',2026,3,25,8,'2026-05-20 07:12:01'),(77,'site-002','sku-013',2026,4,28,9,'2026-05-20 07:12:01'),(78,'site-002','sku-013',2026,5,30,10,'2026-05-20 07:12:01'),(79,'site-002','sku-014',2025,12,165,33,'2026-05-20 07:12:01'),(80,'site-002','sku-014',2026,1,180,36,'2026-05-20 07:12:01'),(81,'site-002','sku-014',2026,2,172,34,'2026-05-20 07:12:01'),(82,'site-002','sku-014',2026,3,178,35,'2026-05-20 07:12:01'),(83,'site-002','sku-014',2026,4,185,37,'2026-05-20 07:12:01'),(84,'site-002','sku-014',2026,5,190,38,'2026-05-20 07:12:01'),(85,'site-002','sku-015',2025,12,120,24,'2026-05-20 07:12:01'),(86,'site-002','sku-015',2026,1,128,25,'2026-05-20 07:12:01'),(87,'site-002','sku-015',2026,2,122,24,'2026-05-20 07:12:01'),(88,'site-002','sku-015',2026,3,125,25,'2026-05-20 07:12:01'),(89,'site-002','sku-015',2026,4,130,26,'2026-05-20 07:12:01'),(90,'site-002','sku-015',2026,5,135,27,'2026-05-20 07:12:01'),(91,'site-002','sku-016',2025,12,85,17,'2026-05-20 07:12:01'),(92,'site-002','sku-016',2026,1,92,18,'2026-05-20 07:12:01'),(93,'site-002','sku-016',2026,2,88,18,'2026-05-20 07:12:01'),(94,'site-002','sku-016',2026,3,95,19,'2026-05-20 07:12:01'),(95,'site-002','sku-016',2026,4,98,20,'2026-05-20 07:12:01'),(96,'site-002','sku-016',2026,5,102,20,'2026-05-20 07:12:01'),(97,'site-002','sku-017',2025,12,42,10,'2026-05-20 07:12:01'),(98,'site-002','sku-017',2026,1,48,12,'2026-05-20 07:12:01'),(99,'site-002','sku-017',2026,2,52,13,'2026-05-20 07:12:01'),(100,'site-002','sku-017',2026,3,58,14,'2026-05-20 07:12:01'),(101,'site-002','sku-017',2026,4,62,15,'2026-05-20 07:12:01'),(102,'site-002','sku-017',2026,5,65,16,'2026-05-20 07:12:01'),(103,'site-002','sku-018',2025,12,35,11,'2026-05-20 07:12:01'),(104,'site-002','sku-018',2026,1,38,12,'2026-05-20 07:12:01'),(105,'site-002','sku-018',2026,2,32,10,'2026-05-20 07:12:01'),(106,'site-002','sku-018',2026,3,35,11,'2026-05-20 07:12:01'),(107,'site-002','sku-018',2026,4,38,12,'2026-05-20 07:12:01'),(108,'site-002','sku-018',2026,5,40,13,'2026-05-20 07:12:01');
/*!40000 ALTER TABLE `monthly_consumption` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `password_reset_requests`
--

DROP TABLE IF EXISTS `password_reset_requests`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `password_reset_requests` (
  `request_id` varchar(36) NOT NULL,
  `user_id` varchar(36) DEFAULT NULL,
  `username_or_email` varchar(255) NOT NULL,
  `status` varchar(20) NOT NULL DEFAULT 'pending',
  `requested_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `completed_at` datetime DEFAULT NULL,
  `completed_by` varchar(36) DEFAULT NULL,
  PRIMARY KEY (`request_id`),
  KEY `user_id` (`user_id`),
  KEY `completed_by` (`completed_by`),
  CONSTRAINT `password_reset_requests_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `users` (`user_id`),
  CONSTRAINT `password_reset_requests_ibfk_2` FOREIGN KEY (`completed_by`) REFERENCES `users` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `password_reset_requests`
--

LOCK TABLES `password_reset_requests` WRITE;
/*!40000 ALTER TABLE `password_reset_requests` DISABLE KEYS */;
INSERT INTO `password_reset_requests` VALUES ('38400ec8-8dd6-4f12-9674-dfda90997297','25791763-2d7e-4198-a2cf-90bac447eebd','ops@aura.com','completed','2026-05-20 06:03:42','2026-05-20 06:05:10','user-001'),('5abbb664-e390-4389-989c-27c80fc15e5d','25791763-2d7e-4198-a2cf-90bac447eebd','ops@aura.com','completed','2026-05-20 06:09:29','2026-05-20 06:10:04','user-001'),('9769b5b8-0e9f-4e06-9e83-72e74b822e77','36874fb2-f5ff-4d8e-ad97-1061eab456bd','ai@aura.com','completed','2026-05-20 02:15:41','2026-05-20 02:15:51','user-001'),('d008bfd9-d635-4735-bfbf-a35c957e204c','25791763-2d7e-4198-a2cf-90bac447eebd','ops@aura.com','completed','2026-05-20 06:05:27','2026-05-20 06:09:06','user-001'),('d06d7489-99b3-43d8-bed9-7b8a0c051967','25791763-2d7e-4198-a2cf-90bac447eebd','ops@aura.com','completed','2026-05-20 06:10:55','2026-05-20 06:11:05','user-001');
/*!40000 ALTER TABLE `password_reset_requests` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `plotter_sections`
--

DROP TABLE IF EXISTS `plotter_sections`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `plotter_sections` (
  `plotter_id` varchar(36) NOT NULL,
  `section_id` int NOT NULL,
  `priority` int NOT NULL DEFAULT '1',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `section_no` int NOT NULL DEFAULT '0' COMMENT 'ìž„ë² ë””ë“œ goto_sec.num ë§¤í•‘ìš© (plotter ì‹œì  ì‹ë³„ìž, ADR-015 ì •ê·œí™”)',
  PRIMARY KEY (`plotter_id`,`section_id`),
  UNIQUE KEY `uq_plotter_section_no` (`plotter_id`,`section_no`),
  KEY `section_id` (`section_id`),
  CONSTRAINT `plotter_sections_ibfk_1` FOREIGN KEY (`plotter_id`) REFERENCES `plotters` (`plotter_id`),
  CONSTRAINT `plotter_sections_ibfk_2` FOREIGN KEY (`section_id`) REFERENCES `sections` (`section_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `plotter_sections`
--

LOCK TABLES `plotter_sections` WRITE;
/*!40000 ALTER TABLE `plotter_sections` DISABLE KEYS */;
INSERT INTO `plotter_sections` VALUES ('plotter-001',1,1,'2026-05-20 07:12:01',1),('plotter-001',2,2,'2026-05-20 07:12:01',2),('plotter-001',3,3,'2026-05-20 07:12:01',3),('plotter-001',4,4,'2026-05-20 07:12:01',4),('plotter-001',5,5,'2026-05-20 07:12:01',5),('plotter-001',6,6,'2026-05-20 07:12:01',6),('plotter-002',7,7,'2026-05-20 07:12:01',7),('plotter-002',8,8,'2026-05-20 07:12:01',8),('plotter-002',9,9,'2026-05-20 07:12:01',9),('plotter-002',10,10,'2026-05-20 07:12:01',10),('plotter-002',11,11,'2026-05-20 07:12:01',11),('plotter-002',12,12,'2026-05-20 07:12:01',12);
/*!40000 ALTER TABLE `plotter_sections` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `plotters`
--

DROP TABLE IF EXISTS `plotters`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `plotters` (
  `plotter_id` varchar(36) NOT NULL,
  `site_id` varchar(36) NOT NULL,
  `plotter_name` varchar(100) NOT NULL,
  `status` enum('idle','scanning','error','offline') NOT NULL DEFAULT 'offline',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`plotter_id`),
  KEY `site_id` (`site_id`),
  CONSTRAINT `plotters_ibfk_1` FOREIGN KEY (`site_id`) REFERENCES `sites` (`site_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `plotters`
--

LOCK TABLES `plotters` WRITE;
/*!40000 ALTER TABLE `plotters` DISABLE KEYS */;
INSERT INTO `plotters` VALUES ('plotter-001','site-001','한사랑 플로터 1호','offline','2026-05-20 07:12:01','2026-05-20 07:12:01'),('plotter-002','site-002','365약국 플로터 1호','offline','2026-05-20 07:12:01','2026-05-20 07:12:01');
/*!40000 ALTER TABLE `plotters` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `purchase_order_items`
--

DROP TABLE IF EXISTS `purchase_order_items`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `purchase_order_items` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `order_id` varchar(36) NOT NULL,
  `sku_id` varchar(36) NOT NULL,
  `recommended_qty` int NOT NULL,
  `approved_qty` int DEFAULT NULL,
  `estimated_stockout` date DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `order_id` (`order_id`),
  KEY `sku_id` (`sku_id`),
  CONSTRAINT `purchase_order_items_ibfk_1` FOREIGN KEY (`order_id`) REFERENCES `purchase_orders` (`order_id`),
  CONSTRAINT `purchase_order_items_ibfk_2` FOREIGN KEY (`sku_id`) REFERENCES `skus` (`sku_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `purchase_order_items`
--

LOCK TABLES `purchase_order_items` WRITE;
/*!40000 ALTER TABLE `purchase_order_items` DISABLE KEYS */;
/*!40000 ALTER TABLE `purchase_order_items` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `purchase_orders`
--

DROP TABLE IF EXISTS `purchase_orders`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `purchase_orders` (
  `order_id` varchar(36) NOT NULL,
  `site_id` varchar(36) NOT NULL,
  `status` varchar(20) NOT NULL DEFAULT 'pending',
  `total_items` int NOT NULL DEFAULT '0',
  `note` text,
  `created_by` varchar(36) NOT NULL,
  `reviewed_by` varchar(36) DEFAULT NULL,
  `reviewed_at` datetime DEFAULT NULL,
  `reject_reason` text,
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`order_id`),
  KEY `site_id` (`site_id`),
  CONSTRAINT `purchase_orders_ibfk_1` FOREIGN KEY (`site_id`) REFERENCES `sites` (`site_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `purchase_orders`
--

LOCK TABLES `purchase_orders` WRITE;
/*!40000 ALTER TABLE `purchase_orders` DISABLE KEYS */;
/*!40000 ALTER TABLE `purchase_orders` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `refill_requests`
--

DROP TABLE IF EXISTS `refill_requests`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `refill_requests` (
  `request_id` varchar(36) NOT NULL,
  `site_id` varchar(36) NOT NULL,
  `sku_id` varchar(36) NOT NULL,
  `requested_qty` int NOT NULL,
  `reason` text,
  `status` varchar(20) NOT NULL DEFAULT 'pending',
  `requested_by` varchar(36) NOT NULL,
  `handled_by` varchar(36) DEFAULT NULL,
  `requested_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `handled_at` datetime DEFAULT NULL,
  PRIMARY KEY (`request_id`),
  KEY `site_id` (`site_id`),
  KEY `sku_id` (`sku_id`),
  KEY `requested_by` (`requested_by`),
  KEY `handled_by` (`handled_by`),
  CONSTRAINT `refill_requests_ibfk_1` FOREIGN KEY (`site_id`) REFERENCES `sites` (`site_id`),
  CONSTRAINT `refill_requests_ibfk_2` FOREIGN KEY (`sku_id`) REFERENCES `skus` (`sku_id`),
  CONSTRAINT `refill_requests_ibfk_3` FOREIGN KEY (`requested_by`) REFERENCES `users` (`user_id`),
  CONSTRAINT `refill_requests_ibfk_4` FOREIGN KEY (`handled_by`) REFERENCES `users` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `refill_requests`
--

LOCK TABLES `refill_requests` WRITE;
/*!40000 ALTER TABLE `refill_requests` DISABLE KEYS */;
INSERT INTO `refill_requests` VALUES ('4ae79574-9879-49d3-9233-a7505c2c8123','site-001','tmp-20763000001136',1,NULL,'pending','17250156-a144-4302-bef4-1a5ba90785f8',NULL,'2026-05-20 17:55:29',NULL),('4f114904-1429-429d-ba50-dafd441d355a','site-001','tmp-20763000001136',1,NULL,'pending','17250156-a144-4302-bef4-1a5ba90785f8',NULL,'2026-05-20 19:54:10',NULL),('7b9bb568-b152-4c91-be7b-66215c9e0f3b','site-001','tmp-20763000001136',1,NULL,'pending','17250156-a144-4302-bef4-1a5ba90785f8',NULL,'2026-05-20 19:58:37',NULL),('86ba0584-9a37-4a87-b3d4-ba8272c26da7','site-001','tmp-20763000001136',1,NULL,'pending','17250156-a144-4302-bef4-1a5ba90785f8',NULL,'2026-05-20 20:15:17',NULL),('938eb8ff-e615-4b7d-b6be-07bb42dbfc85','site-001','tmp-20763000001136',1,NULL,'pending','17250156-a144-4302-bef4-1a5ba90785f8',NULL,'2026-05-20 20:19:34',NULL),('b760f9bb-6abd-4207-9a50-aca0f4e29c4a','site-001','tmp-20763000001136',1,NULL,'pending','17250156-a144-4302-bef4-1a5ba90785f8',NULL,'2026-05-20 20:05:36',NULL),('bd829922-dbea-40ad-a142-8e2dd164acb2','site-001','sku-006',25,NULL,'pending','b13dc11c-e27c-497a-a947-c72573287c3f',NULL,'2026-05-20 02:22:28',NULL),('c36ef4ad-aea6-4473-9b80-96c4d46e5c28','site-001','tmp-20763000001136',1,NULL,'pending','17250156-a144-4302-bef4-1a5ba90785f8',NULL,'2026-05-20 18:00:08',NULL),('d95660f0-317a-4aaf-8583-dd6dfcb4d06d','site-001','tmp-20763000001136',1,NULL,'pending','17250156-a144-4302-bef4-1a5ba90785f8',NULL,'2026-05-20 20:10:49',NULL);
/*!40000 ALTER TABLE `refill_requests` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `regions`
--

DROP TABLE IF EXISTS `regions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `regions` (
  `region_id` varchar(36) NOT NULL,
  `customer_id` varchar(36) NOT NULL,
  `region_name` varchar(100) NOT NULL,
  `is_active` tinyint(1) NOT NULL DEFAULT '1',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`region_id`),
  KEY `customer_id` (`customer_id`),
  CONSTRAINT `regions_ibfk_1` FOREIGN KEY (`customer_id`) REFERENCES `customers` (`customer_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `regions`
--

LOCK TABLES `regions` WRITE;
/*!40000 ALTER TABLE `regions` DISABLE KEYS */;
INSERT INTO `regions` VALUES ('R-1','C-1','Singapore',1,'2026-05-20 07:12:00','2026-05-20 07:12:00');
/*!40000 ALTER TABLE `regions` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `sections`
--

DROP TABLE IF EXISTS `sections`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `sections` (
  `section_id` int NOT NULL AUTO_INCREMENT,
  `section_name` varchar(100) NOT NULL COMMENT 'í‘œì‹œìš© ì´ë¦„ (ìžìœ ë¡­ê²Œ ì„¤ì •)',
  `section_code` varchar(20) NOT NULL COMMENT 'AI ì„œë²„ ì˜ìƒ ìž„ë² ë”©ìš© ì§§ì€ ì½”ë“œ (ADR-030)',
  `zone_id` varchar(36) NOT NULL,
  `x_mm` decimal(7,1) DEFAULT NULL COMMENT 'ìž¥ë¹„ X ì¢Œí‘œ(mm, ì†Œìˆ˜ì  1ìžë¦¬)',
  `y_mm` decimal(7,1) DEFAULT NULL COMMENT 'ìž¥ë¹„ Y ì¢Œí‘œ(mm, ì†Œìˆ˜ì  1ìžë¦¬)',
  `z_mm` decimal(7,1) DEFAULT NULL COMMENT 'ìž¥ë¹„ Z ì¢Œí‘œ(mm, ì†Œìˆ˜ì  1ìžë¦¬)',
  `camera_id` varchar(50) DEFAULT NULL,
  `is_active` tinyint(1) NOT NULL DEFAULT '1',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` datetime DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP,
  `last_scanned_at` datetime DEFAULT NULL,
  PRIMARY KEY (`section_id`),
  UNIQUE KEY `uq_section_code` (`section_code`),
  KEY `zone_id` (`zone_id`),
  CONSTRAINT `sections_ibfk_1` FOREIGN KEY (`zone_id`) REFERENCES `zones` (`zone_id`)
) ENGINE=InnoDB AUTO_INCREMENT=13 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `sections`
--

LOCK TABLES `sections` WRITE;
/*!40000 ALTER TABLE `sections` DISABLE KEYS */;
INSERT INTO `sections` VALUES (1,'항생제 코너','S-1','zone-A',NULL,NULL,NULL,NULL,1,'2026-05-20 07:12:01','2026-05-20 23:44:19','2026-05-20 23:44:20'),(2,'당뇨약 코너','S-2','zone-A',NULL,NULL,NULL,NULL,1,'2026-05-20 07:12:01','2026-05-20 23:34:01','2026-05-20 23:34:02'),(3,'혈압약 코너','S-3','zone-A',NULL,NULL,NULL,NULL,0,'2026-05-20 07:12:01','2026-05-20 23:42:41',NULL),(4,'해열진통제','S-4','zone-B',NULL,NULL,NULL,NULL,1,'2026-05-20 07:12:01',NULL,NULL),(5,'소염진통제','S-5','zone-B',NULL,NULL,NULL,NULL,1,'2026-05-20 07:12:01',NULL,NULL),(6,'위장·항히스타민','S-6','zone-B',NULL,NULL,NULL,NULL,1,'2026-05-20 07:12:01',NULL,NULL),(7,'감기약','S-7','zone-C',NULL,NULL,NULL,NULL,1,'2026-05-20 07:12:01',NULL,NULL),(8,'소화제','S-8','zone-C',NULL,NULL,NULL,NULL,1,'2026-05-20 07:12:01',NULL,NULL),(9,'외용·소독','S-9','zone-C',NULL,NULL,NULL,NULL,1,'2026-05-20 07:12:01',NULL,NULL),(10,'비타민','S-10','zone-D',NULL,NULL,NULL,NULL,1,'2026-05-20 07:12:01',NULL,NULL),(11,'안구·구강','S-11','zone-D',NULL,NULL,NULL,NULL,1,'2026-05-20 07:12:01',NULL,NULL),(12,'예비','S-12','zone-D',NULL,NULL,NULL,NULL,1,'2026-05-20 07:12:01',NULL,NULL);
/*!40000 ALTER TABLE `sections` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `sites`
--

DROP TABLE IF EXISTS `sites`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `sites` (
  `site_id` varchar(36) NOT NULL,
  `region_id` varchar(36) DEFAULT NULL COMMENT 'ì†Œì† ì§€ì—­ (customersâ†’regionsâ†’sites ê³„ì¸µ)',
  `site_name` varchar(100) NOT NULL,
  `address` varchar(255) DEFAULT NULL,
  `timezone` varchar(50) NOT NULL DEFAULT 'Asia/Seoul',
  `is_active` tinyint(1) NOT NULL DEFAULT '1',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`site_id`),
  KEY `region_id` (`region_id`),
  CONSTRAINT `sites_ibfk_1` FOREIGN KEY (`region_id`) REFERENCES `regions` (`region_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `sites`
--

LOCK TABLES `sites` WRITE;
/*!40000 ALTER TABLE `sites` DISABLE KEYS */;
INSERT INTO `sites` VALUES ('site-001','R-1','한사랑종합병원','경기도 성남시 분당구 야탑로 100','Asia/Seoul',1,'2026-05-20 07:12:01','2026-05-20 07:12:01'),('site-002','R-1','365약국 정자점','경기도 성남시 분당구 정자일로 25','Asia/Seoul',1,'2026-05-20 07:12:01','2026-05-20 07:12:01');
/*!40000 ALTER TABLE `sites` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `skus`
--

DROP TABLE IF EXISTS `skus`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `skus` (
  `sku_id` varchar(36) NOT NULL,
  `site_id` varchar(36) NOT NULL,
  `sku_code` varchar(100) NOT NULL,
  `sku_name` varchar(200) NOT NULL,
  `sku_name_en` varchar(200) DEFAULT NULL,
  `category` varchar(100) DEFAULT NULL,
  `unit` varchar(50) DEFAULT NULL,
  `barcode` varchar(100) DEFAULT NULL,
  `safety_stock` int NOT NULL DEFAULT '0',
  `warning_days` int DEFAULT NULL,
  `critical_days` int DEFAULT NULL,
  `is_active` tinyint(1) NOT NULL DEFAULT '1',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  `is_temp` tinyint(1) NOT NULL DEFAULT '0',
  PRIMARY KEY (`sku_id`),
  UNIQUE KEY `uq_site_sku_code` (`site_id`,`sku_code`),
  CONSTRAINT `skus_ibfk_1` FOREIGN KEY (`site_id`) REFERENCES `sites` (`site_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `skus`
--

LOCK TABLES `skus` WRITE;
/*!40000 ALTER TABLE `skus` DISABLE KEYS */;
INSERT INTO `skus` VALUES ('sku-001','site-001','SKU-001','아목시실린 250mg','Amoxicillin 250mg','항생제','캡슐','8801234567001',3,NULL,NULL,1,'2026-05-20 07:12:01','2026-05-20 07:12:01',0),('sku-002','site-001','SKU-002','메트포르민 500mg','Metformin 500mg','당뇨약','정','8801234567002',5,NULL,NULL,1,'2026-05-20 07:12:01','2026-05-20 07:12:01',0),('sku-003','site-001','SKU-003','리시노프릴 10mg','Lisinopril 10mg','혈압약','정','8801234567003',5,NULL,NULL,1,'2026-05-20 07:12:01','2026-05-20 07:12:01',0),('sku-004','site-001','SKU-004','아스피린 500mg','Aspirin 500mg','해열진통제','정','8801234567004',5,NULL,NULL,1,'2026-05-20 07:12:01','2026-05-20 07:12:01',0),('sku-005','site-001','SKU-005','타이레놀 500mg','Tylenol 500mg','해열진통제','정','8801234567005',5,NULL,NULL,1,'2026-05-20 07:12:01','2026-05-20 07:12:01',0),('sku-006','site-001','SKU-006','이부프로펜 200mg','Ibuprofen 200mg','소염진통제','정','8801234567006',5,NULL,NULL,1,'2026-05-20 07:12:01','2026-05-20 07:12:01',0),('sku-007','site-001','SKU-007','오메프라졸 20mg','Omeprazole 20mg','위장약','캡슐','8801234567007',3,NULL,NULL,1,'2026-05-20 07:12:01','2026-05-20 07:12:01',0),('sku-008','site-001','SKU-008','세티리진 10mg','Cetirizine 10mg','항히스타민','정','8801234567008',5,NULL,NULL,1,'2026-05-20 07:12:01','2026-05-20 07:12:01',0),('sku-009','site-002','SKU-009','판콜에이 시럽','Pancolacin Syrup','감기약','병','8809876543009',3,NULL,NULL,1,'2026-05-20 07:12:01','2026-05-20 07:12:01',0),('sku-010','site-002','SKU-010','콜대원 코감기','Coldwon Nasal','감기약','정','8809876543010',5,NULL,NULL,1,'2026-05-20 07:12:01','2026-05-20 07:12:01',0),('sku-011','site-002','SKU-011','베아제 정','Beaze Tab','소화제','정','8809876543011',5,NULL,NULL,1,'2026-05-20 07:12:01','2026-05-20 07:12:01',0),('sku-012','site-002','SKU-012','베타딘 소독액','Betadine Solution','외용·소독','병','8809876543012',3,NULL,NULL,1,'2026-05-20 07:12:01','2026-05-20 07:12:01',0),('sku-013','site-002','SKU-013','후시딘 연고','Fucidin Ointment','외용·항생','튜브','8809876543013',3,NULL,NULL,1,'2026-05-20 07:12:01','2026-05-20 07:12:01',0),('sku-014','site-002','SKU-014','비타민C 1000mg','Vitamin C 1000mg','비타민','정','8809876543014',8,NULL,NULL,1,'2026-05-20 07:12:01','2026-05-20 07:12:01',0),('sku-015','site-002','SKU-015','종합비타민','Multivitamin','비타민','정','8809876543015',8,NULL,NULL,1,'2026-05-20 07:12:01','2026-05-20 07:12:01',0),('sku-016','site-002','SKU-016','마그네슘 250mg','Magnesium 250mg','비타민','정','8809876543016',5,NULL,NULL,1,'2026-05-20 07:12:01','2026-05-20 07:12:01',0),('sku-017','site-002','SKU-017','루핀 인공눈물','Lufin Eye Drops','안과','병','8809876543017',3,NULL,NULL,1,'2026-05-20 07:12:01','2026-05-20 07:12:01',0),('sku-018','site-002','SKU-018','가그린 액','Gargrin Mouthwash','구강','병','8809876543018',3,NULL,NULL,1,'2026-05-20 07:12:01','2026-05-20 07:12:01',0),('tmp-(012076300009113617)2605311002','site-001','TEMP-(012076300009113617)26053110023204476220)02 (012076300009113617)2605311002320447622002 01207630','미등록-(012076300009113617)26053110023204476220)02 (012076300009113617)2605311002320447622002 012076300009113617)2605311002320447622002','미등록-(012076300009113617)26053110023204476220)02 (012076300009113617)2605311002320447622002 012076300009113617)2605311002320447622002',NULL,NULL,'(012076300009113617)26053110023204476220)02 (012076300009113617)2605311002320447622002 0120763000091',0,NULL,NULL,1,'2026-05-20 14:57:07','2026-05-20 14:57:07',1),('tmp-)2076300000119','site-001','TEMP-)2076300000119','미등록-)2076300000119','미등록-)2076300000119',NULL,NULL,')2076300000119',0,NULL,NULL,1,'2026-05-20 15:50:21','2026-05-20 15:50:21',1),('tmp-)2076300009113','site-001','TEMP-)2076300009113','미등록-)2076300009113','미등록-)2076300009113',NULL,NULL,')2076300009113',0,NULL,NULL,1,'2026-05-20 14:55:18','2026-05-20 14:55:18',1),('tmp-20753000091136','site-001','PAN-A','판콜에이','Pankol-A',NULL,NULL,'20753000091136',0,NULL,NULL,1,'2026-05-20 07:28:38','2026-05-20 13:48:59',0),('tmp-20763000001136','site-001','TYL-500','타이레놀 500mg','Tylenol 500mg',NULL,NULL,'20763000001136',0,NULL,NULL,1,'2026-05-20 07:12:46','2026-05-20 13:48:59',0),('tmp-20763000031136','site-001','TEMP-20763000031136','미등록-20763000031136','미등록-20763000031136',NULL,NULL,'20763000031136',0,NULL,NULL,1,'2026-05-20 14:53:29','2026-05-20 14:53:29',1),('tmp-20763000031156','site-001','TEMP-20763000031156','미등록-20763000031156','미등록-20763000031156',NULL,NULL,'20763000031156',0,NULL,NULL,1,'2026-05-20 14:59:15','2026-05-20 14:59:15',1),('tmp-20763000033617','site-001','FES-PLUS','훼스탈 플러스','Festal Plus',NULL,NULL,'20763000033617',0,NULL,NULL,1,'2026-05-20 07:12:46','2026-05-20 13:48:59',0),('tmp-207630000911$6','site-001','TEMP-207630000911$6','미등록-207630000911$6','미등록-207630000911$6',NULL,NULL,'207630000911$6',0,NULL,NULL,1,'2026-05-20 14:57:32','2026-05-20 14:57:32',1),('tmp-20763000091135','site-001','TEMP-20763000091135','미등록-20763000091135','미등록-20763000091135',NULL,NULL,'20763000091135',0,NULL,NULL,1,'2026-05-20 15:32:42','2026-05-20 15:32:42',1),('tmp-20763000091136','site-001','GEB-001','게보린','Geborin',NULL,NULL,'20763000091136',0,NULL,NULL,1,'2026-05-20 07:12:46','2026-05-20 13:48:59',0),('tmp-20763000091196','site-001','TEMP-20763000091196','미등록-20763000091196','미등록-20763000091196',NULL,NULL,'20763000091196',0,NULL,NULL,1,'2026-05-20 15:29:53','2026-05-20 15:29:53',1);
/*!40000 ALTER TABLE `skus` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `users`
--

DROP TABLE IF EXISTS `users`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `users` (
  `user_id` varchar(36) NOT NULL,
  `site_id` varchar(36) NOT NULL,
  `username` varchar(100) NOT NULL,
  `display_name` varchar(100) DEFAULT NULL,
  `email` varchar(200) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `role` varchar(50) NOT NULL,
  `is_active` tinyint(1) NOT NULL DEFAULT '1',
  `is_first_login` tinyint(1) NOT NULL DEFAULT '1',
  `last_login_at` datetime DEFAULT NULL,
  `created_by` varchar(36) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`user_id`),
  UNIQUE KEY `username` (`username`),
  UNIQUE KEY `email` (`email`),
  KEY `site_id` (`site_id`),
  CONSTRAINT `users_ibfk_1` FOREIGN KEY (`site_id`) REFERENCES `sites` (`site_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `users`
--

LOCK TABLES `users` WRITE;
/*!40000 ALTER TABLE `users` DISABLE KEYS */;
INSERT INTO `users` VALUES ('17250156-a144-4302-bef4-1a5ba90785f8','site-001','ops',NULL,'ops@aura.com','$2b$12$MnBNEHC5CWcE/IAUY1AQ/umcMHtOBPP0vobX2mpOSbICon7OW4Ll.','ops_manager',1,0,'2026-05-20 23:04:07','user-001','2026-05-20 07:16:55','2026-05-20 23:04:07'),('user-001','site-001','admin','관리자','admin@aura.com','$2b$12$8Y6FlmX7x0ViMnlY.FnHJ..LgVEOTP3lX5D4uZVgvlQGcRly5zQGq','super_admin',1,1,'2026-05-20 16:05:51',NULL,'2026-05-20 07:12:01','2026-05-20 16:05:51'),('user-002','site-001','ops.hansa','한사랑 운영자','ops.hansa@aura.com','$2b$12$8Y6FlmX7x0ViMnlY.FnHJ..LgVEOTP3lX5D4uZVgvlQGcRly5zQGq','ops_manager',1,0,NULL,NULL,'2026-05-20 07:12:01','2026-05-20 07:12:01'),('user-003','site-002','field.365','365약국 현장','field.365@aura.com','$2b$12$8Y6FlmX7x0ViMnlY.FnHJ..LgVEOTP3lX5D4uZVgvlQGcRly5zQGq','field_manager',1,0,NULL,NULL,'2026-05-20 07:12:01','2026-05-20 07:12:01'),('user-004','site-001','ai.monitor','AI 모니터','ai.monitor@aura.com','$2b$12$8Y6FlmX7x0ViMnlY.FnHJ..LgVEOTP3lX5D4uZVgvlQGcRly5zQGq','ai_monitor',1,0,NULL,NULL,'2026-05-20 07:12:01','2026-05-20 07:12:01');
/*!40000 ALTER TABLE `users` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `zone_permissions`
--

DROP TABLE IF EXISTS `zone_permissions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `zone_permissions` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `user_id` varchar(36) NOT NULL,
  `zone_id` varchar(36) NOT NULL,
  `granted_by` varchar(36) NOT NULL,
  `granted_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_user_zone` (`user_id`,`zone_id`),
  KEY `zone_id` (`zone_id`),
  CONSTRAINT `zone_permissions_ibfk_1` FOREIGN KEY (`user_id`) REFERENCES `users` (`user_id`),
  CONSTRAINT `zone_permissions_ibfk_2` FOREIGN KEY (`zone_id`) REFERENCES `zones` (`zone_id`)
) ENGINE=InnoDB AUTO_INCREMENT=3 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `zone_permissions`
--

LOCK TABLES `zone_permissions` WRITE;
/*!40000 ALTER TABLE `zone_permissions` DISABLE KEYS */;
INSERT INTO `zone_permissions` VALUES (1,'user-003','zone-C','user-001','2026-05-20 07:12:01'),(2,'user-003','zone-D','user-001','2026-05-20 07:12:01');
/*!40000 ALTER TABLE `zone_permissions` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `zones`
--

DROP TABLE IF EXISTS `zones`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `zones` (
  `zone_id` varchar(36) NOT NULL,
  `site_id` varchar(36) NOT NULL,
  `zone_name` varchar(100) NOT NULL,
  `description` varchar(255) DEFAULT NULL,
  `x_max_mm` int DEFAULT NULL,
  `y_max_mm` int DEFAULT NULL,
  `z_min_mm` int DEFAULT NULL,
  `z_max_mm` int DEFAULT NULL,
  `z_optimal_mm` int DEFAULT NULL,
  `is_active` tinyint(1) NOT NULL DEFAULT '1',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`zone_id`),
  KEY `site_id` (`site_id`),
  CONSTRAINT `zones_ibfk_1` FOREIGN KEY (`site_id`) REFERENCES `sites` (`site_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `zones`
--

LOCK TABLES `zones` WRITE;
/*!40000 ALTER TABLE `zones` DISABLE KEYS */;
INSERT INTO `zones` VALUES ('zone-A','site-001','Zone A','처방약 구역',NULL,NULL,NULL,NULL,NULL,1,'2026-05-20 07:12:01','2026-05-20 07:12:01'),('zone-B','site-001','Zone B','OTC 구역',NULL,NULL,NULL,NULL,NULL,1,'2026-05-20 07:12:01','2026-05-20 07:12:01'),('zone-C','site-002','Zone C','종합약 구역',NULL,NULL,NULL,NULL,NULL,1,'2026-05-20 07:12:01','2026-05-20 07:12:01'),('zone-D','site-002','Zone D','비타민·기타 구역',NULL,NULL,NULL,NULL,NULL,1,'2026-05-20 07:12:01','2026-05-20 07:12:01');
/*!40000 ALTER TABLE `zones` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-05-21  0:09:34
