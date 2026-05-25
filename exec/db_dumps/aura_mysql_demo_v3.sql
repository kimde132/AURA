-- MySQL dump 10.13  Distrib 8.0.46, for Linux (x86_64)
--
-- Host: localhost    Database: aura
-- ------------------------------------------------------
-- Server version	8.0.46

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
) ENGINE=InnoDB AUTO_INCREMENT=31 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `alert_settings`
--

LOCK TABLES `alert_settings` WRITE;
/*!40000 ALTER TABLE `alert_settings` DISABLE KEYS */;
INSERT INTO `alert_settings` VALUES (2,'site-001','expiry_critical',7,'days',1,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(3,'site-001','stock_overstock',120,'percent',1,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(4,'site-001','stock_watch',80,'percent',1,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(6,'site-001','stock_critical',20,'percent',1,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(7,'site-001','out_of_stock',0,'qty',1,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(8,'site-001','fps_low',25,'fps',1,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(9,'site-001','ocr_accuracy_low',80,'percent',1,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(11,'site-002','expiry_critical',7,'days',1,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(12,'site-002','stock_overstock',120,'percent',1,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(13,'site-002','stock_watch',80,'percent',1,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(15,'site-002','stock_critical',20,'percent',1,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(16,'site-002','out_of_stock',0,'qty',1,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(17,'site-002','fps_low',25,'fps',1,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(18,'site-002','ocr_accuracy_low',80,'percent',1,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(27,'site-001','stock_warning',50,'percent',1,'user-001','2026-05-26 00:21:26','2026-05-25 14:26:18'),(28,'site-002','stock_warning',50,'percent',1,'user-001','2026-05-26 00:21:26','2026-05-25 14:26:18'),(29,'site-001','expiry_warning',30,'days',1,'user-001','2026-05-26 00:21:26','2026-05-25 14:26:18'),(30,'site-002','expiry_warning',30,'days',1,'user-001','2026-05-26 00:21:26','2026-05-25 14:26:18');
/*!40000 ALTER TABLE `alert_settings` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `camera_roi_mappings`
--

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
INSERT INTO `camera_roi_mappings` VALUES (1,'site-001','camera-001','plotter-001','zone-A',NULL,'한사랑 플로터-001 감시 카메라','2026-05-23 16:58:29','2026-05-25 14:58:06'),(2,'site-002','camera-002','plotter-002','zone-C',NULL,'365약국 플로터-002 감시 카메라','2026-05-23 16:58:29','2026-05-25 14:58:06');
/*!40000 ALTER TABLE `camera_roi_mappings` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `capacity_settings`
--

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
) ENGINE=InnoDB AUTO_INCREMENT=63 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `capacity_settings`
--

LOCK TABLES `capacity_settings` WRITE;
/*!40000 ALTER TABLE `capacity_settings` DISABLE KEYS */;
INSERT INTO `capacity_settings` VALUES (1,'site-001','20760000000001',4,20,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(2,'site-001','20760000000002',5,30,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(3,'site-001','20760000000003',6,25,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(4,'site-001','20760000000004',4,30,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(5,'site-001','20760000000005',4,30,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(6,'site-001','20760000000006',5,25,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(7,'site-001','20760000000007',6,20,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(8,'site-001','20760000000008',6,25,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(9,'site-002','20760000000009',7,15,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(10,'site-002','20760000000010',7,20,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(11,'site-002','20760000000011',8,25,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(12,'site-002','20760000000012',9,10,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(13,'site-002','20760000000019',9,10,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(14,'site-002','20760000000020',10,40,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(15,'site-002','20760000000015',10,30,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(16,'site-002','20760000000016',10,25,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(17,'site-002','20760000000017',11,15,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(18,'site-002','20760000000018',11,15,'user-001','2026-05-26 00:21:26','2026-05-23 16:58:29'),(19,'site-001','20763000001136',1,6,'user-001','2026-05-26 00:21:26','2026-05-25 11:25:01'),(20,'site-001','20753000091136',2,6,'user-001','2026-05-26 00:21:26','2026-05-25 11:25:01'),(55,'site-001','20760000000013',13,20,'user-001','2026-05-26 00:21:26','2026-05-25 14:43:00'),(56,'site-001','20760000000014',14,20,'user-001','2026-05-26 00:21:26','2026-05-25 14:43:00'),(57,'site-001','20760000000101',4,25,'user-001','2026-05-26 00:21:26','2026-05-25 15:16:56'),(58,'site-001','20760000000102',6,20,'user-001','2026-05-26 00:21:26','2026-05-25 15:16:56'),(59,'site-001','20760000000103',4,30,'user-001','2026-05-26 00:21:26','2026-05-25 15:16:56'),(60,'site-001','20760000000104',6,15,'user-001','2026-05-26 00:21:26','2026-05-25 15:16:56'),(61,'site-001','20760000000201',13,25,'user-001','2026-05-26 00:21:26','2026-05-25 15:16:56'),(62,'site-001','20760000000202',14,20,'user-001','2026-05-26 00:21:26','2026-05-25 15:16:56');
/*!40000 ALTER TABLE `capacity_settings` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `customers`
--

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
INSERT INTO `customers` VALUES ('C-1','DHL Korea',1,'2026-05-23 16:58:29','2026-05-23 16:58:29');
/*!40000 ALTER TABLE `customers` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `image_assets`
--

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
) ENGINE=InnoDB AUTO_INCREMENT=124 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `image_assets`
--

LOCK TABLES `image_assets` WRITE;
/*!40000 ALTER TABLE `image_assets` DISABLE KEYS */;
INSERT INTO `image_assets` VALUES (1,'site-001','scan','1716200000001','scan-images/1716200000001/section1/frame1_seed01.jpg',85,'2026-05-20 16:58:29'),(2,'site-001','scan','1716300000001','scan-images/1716300000001/section2/frame1_seed02.jpg',92,'2026-05-22 16:58:29'),(3,'site-001','scan','1716400000001','scan-images/1716400000001/section4/frame1_seed03.jpg',105,'2026-05-22 16:58:29'),(4,'site-002','scan','1716500000002','scan-images/1716500000002/section9/frame1_seed05.jpg',110,'2026-05-22 16:58:29'),(5,'site-002','scan','1716600000001','scan-images/1716600000001/section10/frame1_seed04.jpg',88,'2026-05-22 16:58:29'),(6,'site-001','scan','1779603339205','scan-images/1779603339205/section1/frame1_7b9a2e5e1bed4d48af2646f7b869d871.jpg',NULL,'2026-05-24 06:15:51'),(7,'site-001','scan','1779603397229','scan-images/1779603397229/section1/frame1_89cef045d717424e85ce128dbff53baf.jpg',NULL,'2026-05-24 06:16:49'),(8,'site-001','scan','1779603493597','scan-images/1779603493597/section1/frame1_dbb7a030532243eca5998c51219c5ff8.jpg',NULL,'2026-05-24 06:18:26'),(9,'site-001','scan','1779603505997','scan-images/1779603505997/section1/frame1_17eb0c88931b42efb7e5aca09a4d30d6.jpg',NULL,'2026-05-24 06:18:38'),(10,'site-001','scan','1779604540326','scan-images/1779604540326/section1/frame1_c33ae8c28ee6492aa6e01543536294fb.jpg',NULL,'2026-05-24 06:35:52'),(11,'site-001','scan','1779606273053','scan-images/1779606273053/section1/frame1_41d06dd1b9ee4a318fc47a974f951027.jpg',NULL,'2026-05-24 07:04:45'),(12,'site-001','scan','1779606598331','scan-images/1779606598331/section1/frame1_df46047112154b9ea13f3d4ce55a19b2.jpg',NULL,'2026-05-24 07:10:10'),(13,'site-001','scan','1779606616365','scan-images/1779606616365/section1/frame1_fa40e9880aea416aa124315fc17d339a.jpg',NULL,'2026-05-24 07:10:29'),(14,'site-001','scan','1779606825387','scan-images/1779606825387/section1/frame1_dc88074e4e754b9c8450a908b6ad374a.jpg',NULL,'2026-05-24 07:13:57'),(15,'site-001','scan','1779608137903','scan-images/1779608137903/section1/frame1_0f4cb6414dd94e7c8b4f631564cbf7e4.jpg',NULL,'2026-05-24 07:35:50'),(16,'site-001','scan','1779608156675','scan-images/1779608156675/section1/frame1_772c57dcd0c049f6a041f07069c3ba24.jpg',NULL,'2026-05-24 07:36:09'),(17,'site-001','scan','1779609155133','scan-images/1779609155133/section1/frame1_f8449f243ecd4d69a9e633a51fbddc04.jpg',NULL,'2026-05-24 07:52:47'),(18,'site-001','scan','1779609166447','scan-images/1779609166447/section1/frame1_350133a13f45490db7f64edfacbf766f.jpg',NULL,'2026-05-24 07:52:59'),(19,'site-001','scan','1779609229055','scan-images/1779609229055/section1/frame1_ab7341680e2c4fe29d1225d8ee676f7a.jpg',NULL,'2026-05-24 07:54:01'),(20,'site-001','scan','1779609240315','scan-images/1779609240315/section1/frame1_9405148ececd4bd0b3efe5745c78b654.jpg',NULL,'2026-05-24 07:54:13'),(21,'site-001','scan','1779610766998','scan-images/1779610766998/section1/frame1_344291a7c7874ec5956855bb7c06a273.jpg',NULL,'2026-05-24 08:19:39'),(22,'site-001','scan','1779610780306','scan-images/1779610780306/section1/frame1_4ce99cbab4a04271a85a17611bbd9e3a.jpg',NULL,'2026-05-24 08:19:52'),(23,'site-001','scan','1779611739883','scan-images/1779611739883/section1/frame1_ab5d1d29628e47ef974030358740e58a.jpg',NULL,'2026-05-24 08:35:52'),(24,'site-001','scan','1779611783747','scan-images/1779611783747/section1/frame1_1bec526810a848babd64d9f2fe3e637d.jpg',NULL,'2026-05-24 08:36:36'),(25,'site-001','scan','1779611795337','scan-images/1779611795337/section1/frame1_68045db9516e422db7cf7c8f0d53f3c6.jpg',NULL,'2026-05-24 08:36:48'),(26,'site-001','scan','1779611886713','scan-images/1779611886713/section1/frame1_41d75f0595a248f79950cf46208b5884.jpg',NULL,'2026-05-24 08:38:19'),(27,'site-001','scan','1779611897988','scan-images/1779611897988/section1/frame1_532af8576ec44e8ea89ebaeb9074de35.jpg',NULL,'2026-05-24 08:38:30'),(28,'site-001','scan','1779612377255','scan-images/1779612377255/section1/frame1_82995ff29c0147bb9ec49d2e7179aca1.jpg',NULL,'2026-05-24 08:46:30'),(29,'site-001','scan','1779612388542','scan-images/1779612388542/section1/frame1_e544dd471af04c4bb475ee97177a1335.jpg',NULL,'2026-05-24 08:46:41'),(30,'site-001','scan','1779612464508','scan-images/1779612464508/section1/frame1_1e88bdfff1054a059ed8d2916fa4ff55.jpg',NULL,'2026-05-24 08:47:57'),(31,'site-001','scan','1779612475798','scan-images/1779612475798/section1/frame1_7f40936acfed4fcdb7582e3a244d7008.jpg',NULL,'2026-05-24 08:48:09'),(32,'site-001','scan','1779613778827','scan-images/1779613778827/section1/frame1_f37831facd2d4b5c813d415e6ce2aa34.jpg',NULL,'2026-05-24 09:09:51'),(33,'site-001','scan','1779613790039','scan-images/1779613790039/section1/frame1_81e9e453d2b541e5baa5332201fd0f01.jpg',NULL,'2026-05-24 09:10:03'),(34,'site-001','scan','1779613909411','scan-images/1779613909411/section1/frame1_3dd0f21a1ba5465d999ed7e6fe4d6038.jpg',NULL,'2026-05-24 09:12:03'),(35,'site-001','scan','1779613920677','scan-images/1779613920677/section1/frame1_797982b355f24fbd9a2bb635fc41cb24.jpg',NULL,'2026-05-24 09:12:15'),(36,'site-001','scan','1779614086573','scan-images/1779614086573/section1/frame1_69389dd16e364422a99c61df8edb2183.jpg',NULL,'2026-05-24 09:15:00'),(37,'site-001','scan','1779614097858','scan-images/1779614097858/section1/frame1_16508336f9d24495a41a7b070c67df38.jpg',NULL,'2026-05-24 09:15:12'),(38,'site-001','scan','1779614296322','scan-images/1779614296322/section1/frame1_6922639f0d4e446cb9d18872bab2f562.jpg',NULL,'2026-05-24 09:18:29'),(39,'site-001','scan','1779614308054','scan-images/1779614308054/section1/frame1_0067cf12e8cd4eb5972c53b3607182ab.jpg',NULL,'2026-05-24 09:18:42'),(40,'site-001','scan','1779614616099','scan-images/1779614616099/section1/frame1_4aed39c2448f4d738263536c3dcde189.jpg',NULL,'2026-05-24 09:23:49'),(41,'site-001','scan','1779614627447','scan-images/1779614627447/section1/frame1_5e450de0c3624f8fa396e35be9e7f565.jpg',NULL,'2026-05-24 09:24:01'),(42,'site-001','scan','1779615321083','scan-images/1779615321083/section1/frame1_8efbb2dcaece4287b3f08bdd58f8af50.jpg',NULL,'2026-05-24 09:35:35'),(43,'site-001','scan','1779615332280','scan-images/1779615332280/section1/frame1_6349bdebbdf64835bd0ce71f2f7ce066.jpg',NULL,'2026-05-24 09:35:46'),(44,'site-001','scan','1779615370787','scan-images/1779615370787/section1/frame1_13c0fa553bd244f999ecc7f4765b27e7.jpg',NULL,'2026-05-24 09:36:24'),(45,'site-001','scan','1779615413208','scan-images/1779615413208/section1/frame1_f1b6b9f8595947bcb22b83e1186faf7e.jpg',NULL,'2026-05-24 09:37:07'),(46,'site-001','scan','1779615424830','scan-images/1779615424830/section1/frame1_3d39a61cba284bf6bcb73df5bfac2a4a.jpg',NULL,'2026-05-24 09:37:18'),(47,'site-001','scan','1779615735832','scan-images/1779615735832/section1/frame1_0f54d64b73b842dc9e3143b248e2aea1.jpg',NULL,'2026-05-24 09:42:22'),(48,'site-001','scan','1779615749612','scan-images/1779615749612/section1/frame1_70c0dca0272843ffb6e03a14a3661f6f.jpg',NULL,'2026-05-24 09:42:35'),(49,'site-001','scan','1779615800800','scan-images/1779615800800/section1/frame1_176d067916b64653a5ad735841d65066.jpg',NULL,'2026-05-24 09:43:27'),(50,'site-001','scan','1779615812065','scan-images/1779615812065/section1/frame1_270f7a8e638d4198aef1aa55a4e3c3da.jpg',NULL,'2026-05-24 09:43:38'),(51,'site-001','scan','1779616064667','scan-images/1779616064667/section1/frame1_095f52ed3820497cba9b507fb963d49f.jpg',NULL,'2026-05-24 09:47:48'),(52,'site-001','scan','1779616075994','scan-images/1779616075994/section1/frame1_e1dc0673b18f482c944a47b42ab5d8af.jpg',NULL,'2026-05-24 09:47:59'),(53,'site-001','scan','1779616100997','scan-images/1779616100997/section1/frame1_98e811646fd949058ff97d701a3189a0.jpg',NULL,'2026-05-24 09:48:24'),(54,'site-001','scan','1779616112336','scan-images/1779616112336/section1/frame1_ba19051d4d754ecd83a188ab5df87ea3.jpg',NULL,'2026-05-24 09:48:35'),(55,'site-001','scan','1779616563737','scan-images/1779616563737/section1/frame1_cba285e0753945f09373fdceacc12ea2.jpg',NULL,'2026-05-24 09:56:07'),(56,'site-001','scan','1779616578163','scan-images/1779616578163/section1/frame1_9ca3a16a1c8340fb93da89a0e0396954.jpg',NULL,'2026-05-24 09:56:21'),(57,'site-001','scan','1779617449730','scan-images/1779617449730/section1/frame1_0cf054c5f6ad4769b847756fd4e27faa.jpg',NULL,'2026-05-24 10:10:52'),(58,'site-001','scan','1779617464297','scan-images/1779617464297/section1/frame1_57f9b2eb109b42ea8e5c6a9fcab45f6c.jpg',NULL,'2026-05-24 10:11:06'),(59,'site-001','scan','1779618198978','scan-images/1779618198978/section1/frame1_99d0f3b7e7a243788c2c0160baaf7f00.jpg',NULL,'2026-05-24 10:23:21'),(60,'site-001','scan','1779618210542','scan-images/1779618210542/section1/frame1_bf041015b54c40fc962cd1d77546ef89.jpg',NULL,'2026-05-24 10:23:33'),(61,'site-001','scan','1779619534305','scan-images/1779619534305/section1/frame1_ce3b2cc065284e7683445896e33706b7.jpg',NULL,'2026-05-24 10:45:36'),(62,'site-001','scan','1779619581459','scan-images/1779619581459/section1/frame1_74cb4615c13f4254836933f97e9aac2c.jpg',NULL,'2026-05-24 10:46:23'),(63,'site-001','scan','1779619633037','scan-images/1779619633037/section1/frame1_f8f196c2d6e84952b5e4a7fbf525348a.jpg',NULL,'2026-05-24 10:47:15'),(64,'site-001','scan','1779619749960','scan-images/1779619749960/section1/frame1_63f89bb460e6458cab3bd8ee9b55fab2.jpg',NULL,'2026-05-24 10:49:12'),(65,'site-001','scan','1779619761568','scan-images/1779619761568/section1/frame1_a6d85e96b324443b85ebceb2341db85e.jpg',NULL,'2026-05-24 10:49:24'),(66,'site-001','scan','1779624771822','scan-images/1779624771822/section1/frame1_e4238fc3e3d84feab81b991842fe70cc.jpg',NULL,'2026-05-24 12:12:54'),(67,'site-001','scan','1779624821791','scan-images/1779624821791/section1/frame1_46642b56502a427da45c0bab680690cf.jpg',NULL,'2026-05-24 12:13:45'),(68,'site-001','scan','1779624833241','scan-images/1779624833241/section1/frame1_239d79456d024ebdb83fbcffe1578ed1.jpg',NULL,'2026-05-24 12:13:57'),(69,'site-001','scan','1779633904574','scan-images/1779633904574/section1/frame1_ce00176a49074ffc823751e27d4359fb.jpg',NULL,'2026-05-24 14:45:09'),(70,'site-001','scan','1779633904282','scan-images/1779633904282/section1/frame1_a689451176b74098af971a29986a8b88.jpg',NULL,'2026-05-24 14:45:17'),(71,'site-001','scan','1779635007548','scan-images/1779635007548/section1/frame1_0e0099b01a14416eb8ab7e53fd9a5ac9.jpg',NULL,'2026-05-24 15:03:33'),(72,'site-001','scan','1779635007749','scan-images/1779635007749/section1/frame1_b79938e68b5c48d580d128847203a768.jpg',NULL,'2026-05-24 15:03:38'),(73,'site-001','scan','1779635339009','scan-images/1779635339009/section1/frame1_b0c64c9466404a3dae6d5bf1bd77cb00.jpg',NULL,'2026-05-24 15:09:04'),(74,'site-001','scan','1779635339204','scan-images/1779635339204/section1/frame1_72d75511ec4f455492c3e3d2b6df257c.jpg',NULL,'2026-05-24 15:09:09'),(75,'site-001','scan','1779635964636','scan-images/1779635964636/section1/frame1_b9a3dfb5a3ff43bd957c3b65b4e1d7c4.jpg',NULL,'2026-05-24 15:19:30'),(76,'site-001','scan','1779635964444','scan-images/1779635964444/section1/frame1_72558c7d1a13494db47b48bc6ebe946b.jpg',NULL,'2026-05-24 15:19:35'),(77,'site-001','scan','1779643409503','scan-images/1779643409503/section1/frame1_5aa6892d7a804463a7d090d1486e0567.jpg',NULL,'2026-05-24 17:23:32'),(78,'site-001','scan','1779643421126','scan-images/1779643421126/section1/frame1_845b669ebe2744d8ac96c84f360d5845.jpg',NULL,'2026-05-24 17:23:44'),(79,'site-001','scan','1779708398166','scan-images/1779708398166/section1/frame1_d3ed7c6a80234241b17198f86ffe60cc.jpg',NULL,'2026-05-25 11:26:41'),(80,'site-001','scan','1779708398166','scan-images/1779708398166/section2/frame1_242d5dda3b7e41d89f9ace957a3333c4.jpg',NULL,'2026-05-25 11:26:45'),(81,'site-001','scan','1779708644467','scan-images/1779708644467/section1/frame1_0bd2298bc936427087bb23f08b7ea6d4.jpg',NULL,'2026-05-25 11:30:47'),(82,'site-001','scan','1779708644467','scan-images/1779708644467/section2/frame1_2c159547b8b34babaa2e7a8bb1925fc6.jpg',NULL,'2026-05-25 11:30:50'),(83,'site-001','scan','1779709401363','scan-images/1779709401363/section1/frame1_421e9c89730e43bd802e2e1015442bdc.jpg',NULL,'2026-05-25 11:43:24'),(84,'site-001','scan','1779709401363','scan-images/1779709401363/section2/frame1_49b4ac99be934bfc8c387171cb24edf8.jpg',NULL,'2026-05-25 11:43:27'),(85,'site-001','scan','1779711403741','scan-images/1779711403741/section1/frame1_dde89ba235d24d52bbcb851f1f024cad.jpg',NULL,'2026-05-25 12:16:47'),(86,'site-001','scan','1779711418404','scan-images/1779711418404/section1/frame1_846cfbad9ee24fa5999f0cf08093f16b.jpg',NULL,'2026-05-25 12:17:02'),(87,'site-001','scan','1779711483390','scan-images/1779711483390/section1/frame1_965f0900dd924c8ab1e3b6d3c2715225.jpg',NULL,'2026-05-25 12:18:08'),(88,'site-001','scan','1779711483390','scan-images/1779711483390/section2/frame1_9138bbe7f30e45baaa8def39cfac17ad.jpg',NULL,'2026-05-25 12:18:11'),(89,'site-001','scan','1779711578303','scan-images/1779711578303/section1/frame1_6fbb99305547495a8d48ce0353db35ef.jpg',NULL,'2026-05-25 12:19:42'),(90,'site-001','scan','1779711578303','scan-images/1779711578303/section2/frame1_beb82b092634482a99cc83960a0790d3.jpg',NULL,'2026-05-25 12:19:46'),(91,'site-001','scan','1779711644562','scan-images/1779711644562/section1/frame1_29843dad1001492ea745a0106483f9dc.jpg',NULL,'2026-05-25 12:20:49'),(92,'site-001','scan','1779711644562','scan-images/1779711644562/section2/frame1_6a2a79ef63154837bbe7509a9443710c.jpg',NULL,'2026-05-25 12:20:53'),(93,'site-001','scan','1779712671942','scan-images/1779712671942/section1/frame1_f563a5020b0644b7986b616d82555388.jpg',NULL,'2026-05-25 12:37:56'),(94,'site-001','scan','1779712671942','scan-images/1779712671942/section2/frame1_de3842af53ce4feba0e2243463fd90e3.jpg',NULL,'2026-05-25 12:38:00'),(95,'site-001','scan','1779712685670','scan-images/1779712685670/section1/frame1_03ce48f243b04d9ea9f6bf9327087442.jpg',NULL,'2026-05-25 12:38:09'),(96,'site-001','scan','1779713179887','scan-images/1779713179887/section1/frame1_0347e67e8cb0443181214f8c8f28087e.jpg',NULL,'2026-05-25 12:46:26'),(97,'site-001','scan','1779713193643','scan-images/1779713193643/section1/frame1_921eec4837d94c1496352a5c7e72351b.jpg',NULL,'2026-05-25 12:46:38'),(98,'site-001','scan','1779713772479','scan-images/1779713772479/section1/frame1_d3177a841f65402fbe70da4c49486433.jpg',NULL,'2026-05-25 12:56:19'),(99,'site-001','scan','1779713786211','scan-images/1779713786211/section1/frame1_c40c25f1381a4141884101eed8a327a6.jpg',NULL,'2026-05-25 12:56:31'),(100,'site-001','scan','1779713815754','scan-images/1779713815754/section1/frame1_781d195dd036463ea63b2fd2c0a53a36.jpg',NULL,'2026-05-25 12:57:02'),(101,'site-001','scan','1779713815754','scan-images/1779713815754/section2/frame1_0fda7899d1374003b56e224805db2f8c.jpg',NULL,'2026-05-25 12:57:08'),(102,'site-001','scan','1779713829532','scan-images/1779713829532/section1/frame1_ad80b68be3024536824d5a02ca116fbc.jpg',NULL,'2026-05-25 12:57:14'),(103,'site-001','scan','1779713904935','scan-images/1779713904935/section1/frame1_8d6e3fdca4cf414890cdc67963395519.jpg',NULL,'2026-05-25 12:58:31'),(104,'site-001','scan','1779713918677','scan-images/1779713918677/section1/frame1_faffa053e21d42da962020d2aa06e645.jpg',NULL,'2026-05-25 12:58:43'),(105,'site-001','scan','1779714238616','scan-images/1779714238616/section1/frame1_ee1e5b15a1254587a6d533f6d8f10d78.jpg',NULL,'2026-05-25 13:04:04'),(106,'site-001','scan','1779714238616','scan-images/1779714238616/section2/frame1_8c44a09f0c784fd7b1cf310ae56e064d.jpg',NULL,'2026-05-25 13:04:10'),(107,'site-001','scan','1779714271384','scan-images/1779714271384/section1/frame1_76137b8d2f31440fb0326387cb16661d.jpg',NULL,'2026-05-25 13:04:38'),(108,'site-001','scan','1779714286632','scan-images/1779714286632/section1/frame1_4d7c3678ca234fc38835af74ef406435.jpg',NULL,'2026-05-25 13:04:51'),(109,'site-001','scan','1779715160488','scan-images/1779715160488/section1/frame1_8ac7272fb1a340b2b763b25670b394cf.jpg',NULL,'2026-05-25 13:19:26'),(110,'site-001','scan','1779715175725','scan-images/1779715175725/section1/frame1_75813ad345854ae0bd00e6ec0a0868ee.jpg',NULL,'2026-05-25 13:19:40'),(111,'site-001','scan','1779715365595','scan-images/1779715365595/section1/frame1_3f0e423fe7e24323ab750dc3eec48015.jpg',NULL,'2026-05-25 13:22:52'),(112,'site-001','scan','1779715380813','scan-images/1779715380813/section1/frame1_51140623f20e49f5904a892591cc7244.jpg',NULL,'2026-05-25 13:23:05'),(113,'site-001','scan','1779716040192','scan-images/1779716040192/section1/frame1_c10a26754f844952b170b56232b8a4f4.jpg',NULL,'2026-05-25 13:34:06'),(114,'site-001','scan','1779716055477','scan-images/1779716055477/section1/frame1_5d83f2b6a1d24d8b853802d0a8261eeb.jpg',NULL,'2026-05-25 13:34:19'),(115,'site-001','scan','1779716790593','scan-images/1779716790593/section1/frame1_bbf95c71b5654a9dae7cf8822c479979.jpg',NULL,'2026-05-25 13:46:35'),(116,'site-001','scan','1779716790593','scan-images/1779716790593/section2/frame1_ac074ee9a62b4a6c996b4590e0ec9432.jpg',NULL,'2026-05-25 13:46:39'),(117,'site-001','scan','1779716805891','scan-images/1779716805891/section1/frame1_10a57c28552048c785f0208123363c65.jpg',NULL,'2026-05-25 13:46:49'),(118,'site-001','scan','1779716838368','scan-images/1779716838368/section1/frame1_018711d1dccb42b2815c6f650aa777df.jpg',NULL,'2026-05-25 13:47:23'),(119,'site-001','scan','1779716838368','scan-images/1779716838368/section2/frame1_7d95c099769e47a9b518b6d43a467b28.jpg',NULL,'2026-05-25 13:47:27'),(120,'site-001','scan','1779716853556','scan-images/1779716853556/section1/frame1_e2fee26869e24046aad75b51f29d1c41.jpg',NULL,'2026-05-25 13:47:37'),(121,'site-001','scan','1779718476001','scan-images/1779718476001/section1/frame1_4de0884a6e424a95ab38b5053cc7b5c2.jpg',NULL,'2026-05-25 14:14:40'),(122,'site-001','scan','1779718476001','scan-images/1779718476001/section2/frame1_87acad94e584450a98cc61811cc4cd36.jpg',NULL,'2026-05-25 14:14:46'),(123,'site-001','scan','1779718490954','scan-images/1779718490954/section1/frame1_99f99c0cf17a49a5bf248865325129a4.jpg',NULL,'2026-05-25 14:14:54');
/*!40000 ALTER TABLE `image_assets` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `kpi_snapshots`
--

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
INSERT INTO `kpi_snapshots` VALUES (1,'site-001','2026-04-22',96.20,97.50,92.30,94.80,2.10,85,12,2,'2026-05-23 16:58:29'),(2,'site-001','2026-04-23',96.40,97.80,92.50,95.00,2.00,82,15,1,'2026-05-23 16:58:29'),(3,'site-001','2026-04-24',96.50,98.00,92.80,95.20,1.90,90,18,1,'2026-05-23 16:58:29'),(4,'site-001','2026-04-25',96.80,98.20,93.10,95.40,1.80,78,10,2,'2026-05-23 16:58:29'),(5,'site-001','2026-04-26',97.00,98.40,93.40,95.60,1.70,72,8,1,'2026-05-23 16:58:29'),(6,'site-001','2026-04-27',97.10,98.50,93.50,95.80,1.60,88,14,1,'2026-05-23 16:58:29'),(7,'site-001','2026-04-28',97.20,98.60,93.70,96.00,1.50,92,16,2,'2026-05-23 16:58:29'),(8,'site-001','2026-04-29',97.30,98.70,93.80,96.20,1.50,85,11,1,'2026-05-23 16:58:29'),(9,'site-001','2026-04-30',97.40,98.80,94.00,96.40,1.40,80,12,1,'2026-05-23 16:58:29'),(10,'site-001','2026-05-01',97.50,98.90,94.20,96.50,1.40,76,9,1,'2026-05-23 16:58:29'),(11,'site-001','2026-05-02',97.60,99.00,94.50,96.70,1.30,82,13,0,'2026-05-23 16:58:29'),(12,'site-001','2026-05-03',97.50,99.00,94.30,96.60,1.30,68,7,1,'2026-05-23 16:58:29'),(13,'site-001','2026-05-04',97.40,98.90,94.10,96.50,1.40,72,8,1,'2026-05-23 16:58:29'),(14,'site-001','2026-05-05',97.60,99.10,94.60,96.80,1.30,90,14,0,'2026-05-23 16:58:29'),(15,'site-001','2026-05-06',97.70,99.20,94.80,96.90,1.20,88,16,1,'2026-05-23 16:58:29'),(16,'site-001','2026-05-07',97.80,99.20,95.00,97.00,1.20,85,12,0,'2026-05-23 16:58:29'),(17,'site-001','2026-05-08',97.90,99.30,95.20,97.10,1.10,82,11,1,'2026-05-23 16:58:29'),(18,'site-001','2026-05-09',97.80,99.30,95.10,97.00,1.10,78,10,1,'2026-05-23 16:58:29'),(19,'site-001','2026-05-10',97.90,99.40,95.30,97.10,1.10,74,9,0,'2026-05-23 16:58:29'),(20,'site-001','2026-05-11',98.00,99.40,95.50,97.20,1.00,86,13,0,'2026-05-23 16:58:29'),(21,'site-001','2026-05-12',98.10,99.50,95.70,97.30,1.00,92,17,1,'2026-05-23 16:58:29'),(22,'site-001','2026-05-13',98.20,99.50,95.80,97.40,0.95,88,14,0,'2026-05-23 16:58:29'),(23,'site-001','2026-05-14',98.20,99.50,95.90,97.40,0.95,85,12,1,'2026-05-23 16:58:29'),(24,'site-001','2026-05-15',98.30,99.60,96.00,97.50,0.90,80,11,0,'2026-05-23 16:58:29'),(25,'site-001','2026-05-16',98.20,99.50,95.80,97.40,0.95,72,8,0,'2026-05-23 16:58:29'),(26,'site-001','2026-05-17',98.30,99.60,96.10,97.50,0.90,78,10,1,'2026-05-23 16:58:29'),(27,'site-001','2026-05-18',98.40,99.60,96.30,97.60,0.85,82,13,0,'2026-05-23 16:58:29'),(28,'site-001','2026-05-19',98.40,99.70,96.40,97.70,0.85,88,14,0,'2026-05-23 16:58:29'),(29,'site-001','2026-05-20',98.50,99.70,96.50,97.70,0.80,90,15,0,'2026-05-23 16:58:29'),(30,'site-001','2026-05-21',98.50,99.70,96.50,97.80,0.80,85,12,1,'2026-05-23 16:58:29'),(31,'site-002','2026-04-22',92.50,95.20,88.40,91.60,3.50,125,22,4,'2026-05-23 16:58:29'),(32,'site-002','2026-04-23',92.80,95.40,88.60,91.80,3.40,130,25,3,'2026-05-23 16:58:29'),(33,'site-002','2026-04-24',93.00,95.60,88.80,92.00,3.30,128,20,3,'2026-05-23 16:58:29'),(34,'site-002','2026-04-25',93.20,95.80,89.00,92.20,3.20,122,18,4,'2026-05-23 16:58:29'),(35,'site-002','2026-04-26',93.40,96.00,89.20,92.40,3.10,110,15,2,'2026-05-23 16:58:29'),(36,'site-002','2026-04-27',93.50,96.10,89.40,92.60,3.00,132,24,3,'2026-05-23 16:58:29'),(37,'site-002','2026-04-28',93.70,96.20,89.60,92.80,2.90,135,26,2,'2026-05-23 16:58:29'),(38,'site-002','2026-04-29',93.80,96.30,89.80,93.00,2.80,128,22,3,'2026-05-23 16:58:29'),(39,'site-002','2026-04-30',94.00,96.50,90.00,93.20,2.70,130,23,2,'2026-05-23 16:58:29'),(40,'site-002','2026-05-01',94.10,96.60,90.20,93.40,2.70,122,19,2,'2026-05-23 16:58:29'),(41,'site-002','2026-05-02',94.30,96.80,90.50,93.60,2.60,125,20,1,'2026-05-23 16:58:29'),(42,'site-002','2026-05-03',94.20,96.70,90.30,93.50,2.70,108,14,3,'2026-05-23 16:58:29'),(43,'site-002','2026-05-04',94.40,96.90,90.60,93.70,2.60,115,17,2,'2026-05-23 16:58:29'),(44,'site-002','2026-05-05',94.50,97.00,90.80,93.80,2.50,132,25,1,'2026-05-23 16:58:29'),(45,'site-002','2026-05-06',94.70,97.20,91.00,94.00,2.40,138,28,2,'2026-05-23 16:58:29'),(46,'site-002','2026-05-07',94.80,97.30,91.20,94.20,2.30,130,22,1,'2026-05-23 16:58:29'),(47,'site-002','2026-05-08',95.00,97.40,91.40,94.40,2.20,128,21,2,'2026-05-23 16:58:29'),(48,'site-002','2026-05-09',95.10,97.50,91.50,94.50,2.20,122,19,1,'2026-05-23 16:58:29'),(49,'site-002','2026-05-10',95.20,97.60,91.70,94.60,2.10,118,17,1,'2026-05-23 16:58:29'),(50,'site-002','2026-05-11',95.30,97.70,91.90,94.70,2.00,132,24,0,'2026-05-23 16:58:29'),(51,'site-002','2026-05-12',95.40,97.80,92.00,94.80,2.00,140,28,1,'2026-05-23 16:58:29'),(52,'site-002','2026-05-13',95.50,97.90,92.20,94.90,1.90,135,26,0,'2026-05-23 16:58:29'),(53,'site-002','2026-05-14',95.60,98.00,92.30,95.00,1.90,130,23,1,'2026-05-23 16:58:29'),(54,'site-002','2026-05-15',95.70,98.10,92.50,95.10,1.80,125,20,0,'2026-05-23 16:58:29'),(55,'site-002','2026-05-16',95.50,98.00,92.20,94.90,1.90,112,16,1,'2026-05-23 16:58:29'),(56,'site-002','2026-05-17',95.70,98.10,92.50,95.10,1.80,122,19,0,'2026-05-23 16:58:29'),(57,'site-002','2026-05-18',95.80,98.20,92.70,95.20,1.70,128,22,1,'2026-05-23 16:58:29'),(58,'site-002','2026-05-19',95.90,98.30,92.80,95.30,1.70,135,26,0,'2026-05-23 16:58:29'),(59,'site-002','2026-05-20',96.00,98.40,93.00,95.40,1.60,138,28,0,'2026-05-23 16:58:29'),(60,'site-002','2026-05-21',96.10,98.40,93.10,95.50,1.60,132,25,1,'2026-05-23 16:58:29');
/*!40000 ALTER TABLE `kpi_snapshots` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `monthly_consumption`
--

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
INSERT INTO `monthly_consumption` VALUES (1,'site-001','20760000000001',2025,12,85,17,'2026-05-25 15:16:56'),(2,'site-001','20760000000001',2026,1,92,19,'2026-05-25 15:16:56'),(3,'site-001','20760000000001',2026,2,78,16,'2026-05-25 15:16:56'),(4,'site-001','20760000000001',2026,3,68,14,'2026-05-25 15:16:56'),(5,'site-001','20760000000001',2026,4,62,12,'2026-05-25 15:16:56'),(6,'site-001','20760000000001',2026,5,58,11,'2026-05-25 15:16:56'),(7,'site-001','20760000000002',2025,12,120,24,'2026-05-25 15:16:56'),(8,'site-001','20760000000002',2026,1,125,25,'2026-05-25 15:16:56'),(9,'site-001','20760000000002',2026,2,118,23,'2026-05-25 15:16:56'),(10,'site-001','20760000000002',2026,3,122,24,'2026-05-25 15:16:56'),(11,'site-001','20760000000002',2026,4,130,26,'2026-05-25 15:16:56'),(12,'site-001','20760000000002',2026,5,128,25,'2026-05-25 15:16:56'),(13,'site-001','20760000000003',2025,12,95,19,'2026-05-25 15:16:56'),(14,'site-001','20760000000003',2026,1,98,20,'2026-05-25 15:16:56'),(15,'site-001','20760000000003',2026,2,102,20,'2026-05-25 15:16:56'),(16,'site-001','20760000000003',2026,3,100,20,'2026-05-25 15:16:56'),(17,'site-001','20760000000003',2026,4,105,21,'2026-05-25 15:16:56'),(18,'site-001','20760000000003',2026,5,108,22,'2026-05-25 15:16:56'),(19,'site-001','20760000000004',2025,12,72,18,'2026-05-25 15:16:56'),(20,'site-001','20760000000004',2026,1,88,22,'2026-05-25 15:16:56'),(21,'site-001','20760000000004',2026,2,65,16,'2026-05-25 15:16:56'),(22,'site-001','20760000000004',2026,3,45,11,'2026-05-25 15:16:56'),(23,'site-001','20760000000004',2026,4,38,9,'2026-05-25 15:16:56'),(24,'site-001','20760000000004',2026,5,42,10,'2026-05-25 15:16:56'),(25,'site-001','20760000000005',2025,12,110,28,'2026-05-25 15:16:56'),(26,'site-001','20760000000005',2026,1,135,34,'2026-05-25 15:16:56'),(27,'site-001','20760000000005',2026,2,95,24,'2026-05-25 15:16:56'),(28,'site-001','20760000000005',2026,3,68,17,'2026-05-25 15:16:56'),(29,'site-001','20760000000005',2026,4,55,14,'2026-05-25 15:16:56'),(30,'site-001','20760000000005',2026,5,62,15,'2026-05-25 15:16:56'),(31,'site-001','20760000000006',2025,12,55,14,'2026-05-25 15:16:56'),(32,'site-001','20760000000006',2026,1,62,15,'2026-05-25 15:16:56'),(33,'site-001','20760000000006',2026,2,48,12,'2026-05-25 15:16:56'),(34,'site-001','20760000000006',2026,3,52,13,'2026-05-25 15:16:56'),(35,'site-001','20760000000006',2026,4,58,14,'2026-05-25 15:16:56'),(36,'site-001','20760000000006',2026,5,60,15,'2026-05-25 15:16:56'),(37,'site-001','20760000000007',2025,12,40,10,'2026-05-25 15:16:56'),(38,'site-001','20760000000007',2026,1,42,10,'2026-05-25 15:16:56'),(39,'site-001','20760000000007',2026,2,45,11,'2026-05-25 15:16:56'),(40,'site-001','20760000000007',2026,3,48,12,'2026-05-25 15:16:56'),(41,'site-001','20760000000007',2026,4,50,12,'2026-05-25 15:16:56'),(42,'site-001','20760000000007',2026,5,52,13,'2026-05-25 15:16:56'),(43,'site-001','20760000000008',2025,12,32,8,'2026-05-25 15:16:56'),(44,'site-001','20760000000008',2026,1,28,7,'2026-05-25 15:16:56'),(45,'site-001','20760000000008',2026,2,42,11,'2026-05-25 15:16:56'),(46,'site-001','20760000000008',2026,3,85,21,'2026-05-25 15:16:56'),(47,'site-001','20760000000008',2026,4,105,26,'2026-05-25 15:16:56'),(48,'site-001','20760000000008',2026,5,98,24,'2026-05-25 15:16:56'),(49,'site-002','20760000000009',2025,12,60,15,'2026-05-25 15:16:56'),(50,'site-002','20760000000009',2026,1,72,18,'2026-05-25 15:16:56'),(51,'site-002','20760000000009',2026,2,55,14,'2026-05-25 15:16:56'),(52,'site-002','20760000000009',2026,3,35,9,'2026-05-25 15:16:56'),(53,'site-002','20760000000009',2026,4,28,7,'2026-05-25 15:16:56'),(54,'site-002','20760000000009',2026,5,32,8,'2026-05-25 15:16:56'),(55,'site-002','20760000000010',2025,12,85,21,'2026-05-25 15:16:56'),(56,'site-002','20760000000010',2026,1,102,25,'2026-05-25 15:16:56'),(57,'site-002','20760000000010',2026,2,78,19,'2026-05-25 15:16:56'),(58,'site-002','20760000000010',2026,3,48,12,'2026-05-25 15:16:56'),(59,'site-002','20760000000010',2026,4,40,10,'2026-05-25 15:16:56'),(60,'site-002','20760000000010',2026,5,45,11,'2026-05-25 15:16:56'),(61,'site-002','20760000000011',2025,12,68,17,'2026-05-25 15:16:56'),(62,'site-002','20760000000011',2026,1,72,18,'2026-05-25 15:16:56'),(63,'site-002','20760000000011',2026,2,65,16,'2026-05-25 15:16:56'),(64,'site-002','20760000000011',2026,3,70,17,'2026-05-25 15:16:56'),(65,'site-002','20760000000011',2026,4,75,18,'2026-05-25 15:16:56'),(66,'site-002','20760000000011',2026,5,78,19,'2026-05-25 15:16:56'),(67,'site-002','20760000000012',2025,12,25,8,'2026-05-25 15:16:56'),(68,'site-002','20760000000012',2026,1,28,9,'2026-05-25 15:16:56'),(69,'site-002','20760000000012',2026,2,22,7,'2026-05-25 15:16:56'),(70,'site-002','20760000000012',2026,3,28,9,'2026-05-25 15:16:56'),(71,'site-002','20760000000012',2026,4,35,11,'2026-05-25 15:16:56'),(72,'site-002','20760000000012',2026,5,38,12,'2026-05-25 15:16:56'),(73,'site-002','20760000000019',2025,12,18,6,'2026-05-25 15:16:56'),(74,'site-002','20760000000019',2026,1,22,7,'2026-05-25 15:16:56'),(75,'site-002','20760000000019',2026,2,20,7,'2026-05-25 15:16:56'),(76,'site-002','20760000000019',2026,3,25,8,'2026-05-25 15:16:56'),(77,'site-002','20760000000019',2026,4,28,9,'2026-05-25 15:16:56'),(78,'site-002','20760000000019',2026,5,30,10,'2026-05-25 15:16:56'),(79,'site-002','20760000000020',2025,12,165,33,'2026-05-25 15:16:56'),(80,'site-002','20760000000020',2026,1,180,36,'2026-05-25 15:16:56'),(81,'site-002','20760000000020',2026,2,172,34,'2026-05-25 15:16:56'),(82,'site-002','20760000000020',2026,3,178,35,'2026-05-25 15:16:56'),(83,'site-002','20760000000020',2026,4,185,37,'2026-05-25 15:16:56'),(84,'site-002','20760000000020',2026,5,190,38,'2026-05-25 15:16:56'),(85,'site-002','20760000000015',2025,12,120,24,'2026-05-25 15:16:56'),(86,'site-002','20760000000015',2026,1,128,25,'2026-05-25 15:16:56'),(87,'site-002','20760000000015',2026,2,122,24,'2026-05-25 15:16:56'),(88,'site-002','20760000000015',2026,3,125,25,'2026-05-25 15:16:56'),(89,'site-002','20760000000015',2026,4,130,26,'2026-05-25 15:16:56'),(90,'site-002','20760000000015',2026,5,135,27,'2026-05-25 15:16:56'),(91,'site-002','20760000000016',2025,12,85,17,'2026-05-25 15:16:56'),(92,'site-002','20760000000016',2026,1,92,18,'2026-05-25 15:16:56'),(93,'site-002','20760000000016',2026,2,88,18,'2026-05-25 15:16:56'),(94,'site-002','20760000000016',2026,3,95,19,'2026-05-25 15:16:56'),(95,'site-002','20760000000016',2026,4,98,20,'2026-05-25 15:16:56'),(96,'site-002','20760000000016',2026,5,102,20,'2026-05-25 15:16:56'),(97,'site-002','20760000000017',2025,12,42,10,'2026-05-25 15:16:56'),(98,'site-002','20760000000017',2026,1,48,12,'2026-05-25 15:16:56'),(99,'site-002','20760000000017',2026,2,52,13,'2026-05-25 15:16:56'),(100,'site-002','20760000000017',2026,3,58,14,'2026-05-25 15:16:56'),(101,'site-002','20760000000017',2026,4,62,15,'2026-05-25 15:16:56'),(102,'site-002','20760000000017',2026,5,65,16,'2026-05-25 15:16:56'),(103,'site-002','20760000000018',2025,12,35,11,'2026-05-25 15:16:56'),(104,'site-002','20760000000018',2026,1,38,12,'2026-05-25 15:16:56'),(105,'site-002','20760000000018',2026,2,32,10,'2026-05-25 15:16:56'),(106,'site-002','20760000000018',2026,3,35,11,'2026-05-25 15:16:56'),(107,'site-002','20760000000018',2026,4,38,12,'2026-05-25 15:16:56'),(108,'site-002','20760000000018',2026,5,40,13,'2026-05-25 15:16:56');
/*!40000 ALTER TABLE `monthly_consumption` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `password_reset_requests`
--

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
/*!40000 ALTER TABLE `password_reset_requests` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `plotter_sections`
--

/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `plotter_sections` (
  `plotter_id` varchar(36) NOT NULL,
  `section_id` int NOT NULL,
  `section_no` int NOT NULL COMMENT 'ìž„ë² ë””ë“œ goto_sec.num ë§¤í•‘ìš© (plotter ì‹œì  ì‹ë³„ìž)',
  `priority` int NOT NULL DEFAULT '1',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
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
INSERT INTO `plotter_sections` VALUES ('plotter-001',1,1,1,'2026-05-23 16:58:29'),('plotter-001',2,2,2,'2026-05-23 16:58:29'),('plotter-001',4,4,4,'2026-05-23 16:58:29'),('plotter-001',5,5,5,'2026-05-23 16:58:29'),('plotter-001',6,6,6,'2026-05-23 16:58:29'),('plotter-001',13,13,13,'2026-05-25 14:43:00'),('plotter-001',14,14,14,'2026-05-25 14:43:00'),('plotter-002',7,7,7,'2026-05-23 16:58:29'),('plotter-002',8,8,8,'2026-05-23 16:58:29'),('plotter-002',9,9,9,'2026-05-23 16:58:29'),('plotter-002',10,10,10,'2026-05-23 16:58:29'),('plotter-002',11,11,11,'2026-05-23 16:58:29'),('plotter-002',12,12,12,'2026-05-23 16:58:29');
/*!40000 ALTER TABLE `plotter_sections` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `plotters`
--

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
INSERT INTO `plotters` VALUES ('plotter-001','site-001','한사랑 플로터 1호','offline','2026-05-23 16:58:29','2026-05-26 00:21:26'),('plotter-002','site-002','365약국 플로터 1호','offline','2026-05-23 16:58:29','2026-05-26 00:21:26');
/*!40000 ALTER TABLE `plotters` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `purchase_order_items`
--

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
/*!40000 ALTER TABLE `refill_requests` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `regions`
--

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
INSERT INTO `regions` VALUES ('R-1','C-1','Singapore',1,'2026-05-23 16:58:29','2026-05-23 16:58:29');
/*!40000 ALTER TABLE `regions` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `sections`
--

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
  `last_scanned_at` datetime DEFAULT NULL COMMENT 'NULL = í•œ ë²ˆë„ ìŠ¤ìº”ë˜ì§€ ì•Šì€ ì„¹ì…˜ (ì´ˆê¸° ìŠ¤ìº” íŒë‹¨ ê¸°ì¤€)',
  `is_active` tinyint(1) NOT NULL DEFAULT '1',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` datetime DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`section_id`),
  UNIQUE KEY `uq_section_code` (`section_code`),
  KEY `zone_id` (`zone_id`),
  CONSTRAINT `sections_ibfk_1` FOREIGN KEY (`zone_id`) REFERENCES `zones` (`zone_id`)
) ENGINE=InnoDB AUTO_INCREMENT=15 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `sections`
--

LOCK TABLES `sections` WRITE;
/*!40000 ALTER TABLE `sections` DISABLE KEYS */;
INSERT INTO `sections` VALUES (1,'해열진통제 코너','S-1','zone-A',100.0,200.0,NULL,NULL,'2026-05-25 22:21:26',1,'2026-05-23 16:58:29','2026-05-25 15:21:26'),(2,'감기약 코너','S-2','zone-A',300.0,200.0,NULL,NULL,'2026-05-25 22:21:26',1,'2026-05-23 16:58:29','2026-05-25 15:21:26'),(4,'해열진통제','S-4','zone-B',NULL,NULL,NULL,NULL,'2026-05-25 18:21:26',1,'2026-05-23 16:58:29','2026-05-25 15:21:26'),(5,'소염진통제','S-5','zone-B',NULL,NULL,NULL,NULL,'2026-05-25 18:21:26',1,'2026-05-23 16:58:29','2026-05-25 15:21:26'),(6,'위장·항히스타민','S-6','zone-B',NULL,NULL,NULL,NULL,'2026-05-25 18:21:26',1,'2026-05-23 16:58:29','2026-05-25 15:21:26'),(7,'감기약','S-7','zone-C',NULL,NULL,NULL,NULL,'2026-05-25 18:21:26',1,'2026-05-23 16:58:29','2026-05-25 15:21:26'),(8,'소화제','S-8','zone-C',NULL,NULL,NULL,NULL,'2026-05-25 18:21:26',1,'2026-05-23 16:58:29','2026-05-25 15:21:26'),(9,'외용·소독','S-9','zone-C',NULL,NULL,NULL,NULL,'2026-05-25 18:21:26',1,'2026-05-23 16:58:29','2026-05-25 15:21:26'),(10,'비타민','S-10','zone-D',NULL,NULL,NULL,NULL,'2026-05-25 18:21:26',1,'2026-05-23 16:58:29','2026-05-25 15:21:26'),(11,'안구·구강','S-11','zone-D',NULL,NULL,NULL,NULL,'2026-05-25 18:21:26',1,'2026-05-23 16:58:29','2026-05-25 15:21:26'),(12,'예비','S-12','zone-D',NULL,NULL,NULL,NULL,'2026-05-25 18:21:26',1,'2026-05-23 16:58:29','2026-05-25 15:21:26'),(13,'비타민 코너','S-13','zone-C-001',100.0,400.0,0.0,NULL,'2026-05-25 18:21:26',1,'2026-05-25 14:43:00','2026-05-25 15:21:26'),(14,'영양보조','S-14','zone-C-001',300.0,400.0,0.0,NULL,'2026-05-25 18:21:26',1,'2026-05-25 14:43:00','2026-05-25 15:21:26');
/*!40000 ALTER TABLE `sections` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `sites`
--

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
INSERT INTO `sites` VALUES ('site-001','R-1','한사랑종합병원','경기도 성남시 분당구 야탑로 100','Asia/Seoul',1,'2026-05-23 16:58:29','2026-05-25 13:52:03'),('site-002','R-1','365약국 정자점','경기도 성남시 분당구 정자일로 25','Asia/Seoul',1,'2026-05-23 16:58:29','2026-05-25 13:52:03');
/*!40000 ALTER TABLE `sites` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `skus`
--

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
  `is_temp` tinyint(1) NOT NULL DEFAULT '0',
  `safety_stock` int NOT NULL DEFAULT '0',
  `warning_days` int DEFAULT NULL,
  `critical_days` int DEFAULT NULL,
  `is_active` tinyint(1) NOT NULL DEFAULT '1',
  `created_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `updated_at` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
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
INSERT INTO `skus` VALUES ('20753000091136','site-001','PAN-A','판콜에이 정 500mg','Pankol-A Tab 500mg',NULL,NULL,'20753000091136',0,0,NULL,NULL,1,'2026-05-25 00:21:26','2026-05-26 00:21:26'),('20760000000001','site-001','SKU-001','아목시실린 250mg','Amoxicillin 250mg','항생제','캡슐','20760000000001',0,3,NULL,NULL,1,'2026-05-25 00:21:26','2026-05-26 00:21:26'),('20760000000002','site-001','SKU-002','메트포르민 500mg','Metformin 500mg','당뇨약','정','20760000000002',0,5,NULL,NULL,1,'2026-05-25 00:21:26','2026-05-26 00:21:26'),('20760000000003','site-001','SKU-003','리시노프릴 10mg','Lisinopril 10mg','혈압약','정','20760000000003',0,5,NULL,NULL,1,'2026-05-25 00:21:26','2026-05-26 00:21:26'),('20760000000004','site-001','SKU-004','아스피린 500mg','Aspirin 500mg','해열진통제','정','20760000000004',0,5,NULL,NULL,1,'2026-05-25 00:21:26','2026-05-26 00:21:26'),('20760000000005','site-001','SKU-005','타이레놀 500mg PM','Tylenol 500mg PM','해열진통제','정','20760000000005',0,5,NULL,NULL,1,'2026-05-25 00:21:26','2026-05-26 00:21:26'),('20760000000006','site-001','SKU-006','이부프로펜 200mg','Ibuprofen 200mg','소염진통제','정','20760000000006',0,5,NULL,NULL,1,'2026-05-25 00:21:26','2026-05-26 00:21:26'),('20760000000007','site-001','SKU-007','오메프라졸 20mg','Omeprazole 20mg','위장약','캡슐','20760000000007',0,3,NULL,NULL,1,'2026-05-25 00:21:26','2026-05-26 00:21:26'),('20760000000008','site-001','SKU-008','세티리진 10mg','Cetirizine 10mg','항히스타민','정','20760000000008',0,5,NULL,NULL,1,'2026-05-25 00:21:26','2026-05-26 00:21:26'),('20760000000009','site-002','SKU-009','판콜에이 시럽','Pancolacin Syrup','감기약','병','20760000000009',0,3,NULL,NULL,1,'2026-05-25 00:21:26','2026-05-26 00:21:26'),('20760000000010','site-002','SKU-010','콜대원 코감기','Coldwon Nasal','감기약','정','20760000000010',0,5,NULL,NULL,1,'2026-05-25 00:21:26','2026-05-26 00:21:26'),('20760000000011','site-002','SKU-011','베아제 정','Beaze Tab','소화제','정','20760000000011',0,5,NULL,NULL,1,'2026-05-25 00:21:26','2026-05-26 00:21:26'),('20760000000012','site-002','SKU-012','베타딘 소독액','Betadine Solution','외용·소독','병','20760000000012',0,3,NULL,NULL,1,'2026-05-25 00:21:26','2026-05-26 00:21:26'),('20760000000013','site-001','VTC-001','비타민C 정','Vitamin C Tab','비타민','정','20760000000013',0,5,NULL,NULL,1,'2026-05-25 00:21:26','2026-05-26 00:21:26'),('20760000000014','site-001','오메가3','오메가3 캡슐','Omega-3 Cap','영양보조','캡슐','20760000000014',0,5,NULL,NULL,1,'2026-05-25 00:21:26','2026-05-26 00:21:26'),('20760000000015','site-002','SKU-015','종합비타민','Multivitamin','비타민','정','20760000000015',0,8,NULL,NULL,1,'2026-05-25 00:21:26','2026-05-26 00:21:26'),('20760000000016','site-002','SKU-016','마그네슘 250mg','Magnesium 250mg','비타민','정','20760000000016',0,5,NULL,NULL,1,'2026-05-25 00:21:26','2026-05-26 00:21:26'),('20760000000017','site-002','SKU-017','루핀 인공눈물','Lufin Eye Drops','안과','병','20760000000017',0,3,NULL,NULL,1,'2026-05-25 00:21:26','2026-05-26 00:21:26'),('20760000000018','site-002','SKU-018','가그린 액','Gargrin Mouthwash','구강','병','20760000000018',0,3,NULL,NULL,1,'2026-05-25 00:21:26','2026-05-26 00:21:26'),('20760000000019','site-002','SKU-013','후시딘 연고','Fucidin Ointment','외용·항생','튜브','20760000000019',0,3,NULL,NULL,1,'2026-05-25 00:21:26','2026-05-26 00:21:26'),('20760000000020','site-002','SKU-014','비타민C 1000mg','Vitamin C 1000mg','비타민','정','20760000000020',0,8,NULL,NULL,1,'2026-05-25 00:21:26','2026-05-26 00:21:26'),('20760000000101','site-001','GBR-001','게보린 정','Geborin Tab','해열진통제','정','20760000000101',0,5,NULL,NULL,1,'2026-05-25 00:21:26','2026-05-26 00:21:26'),('20760000000102','site-001','FST-001','훼스탈 플러스','Festal Plus','소화제','정','20760000000102',0,5,NULL,NULL,1,'2026-05-25 00:21:26','2026-05-26 00:21:26'),('20760000000103','site-001','BAY-001','바이엘 아스피린','Bayer Aspirin','해열진통제','정','20760000000103',0,5,NULL,NULL,1,'2026-05-25 00:21:26','2026-05-26 00:21:26'),('20760000000104','site-001','TUM-001','텀스 제산제','Tums Antacid','위장약','정','20760000000104',0,5,NULL,NULL,1,'2026-05-25 00:21:26','2026-05-26 00:21:26'),('20760000000201','site-001','VIT-D','비타민D 1000IU','Vitamin D 1000IU','비타민','정','20760000000201',0,5,NULL,NULL,1,'2026-05-25 00:21:26','2026-05-26 00:21:26'),('20760000000202','site-001','PRB-001','프로바이오틱스','Probiotics','영양보조','캡슐','20760000000202',0,5,NULL,NULL,1,'2026-05-25 00:21:26','2026-05-26 00:21:26'),('20763000001136','site-001','TY500','타이레놀 500mg','Tylenol 500mg',NULL,NULL,'20763000001136',1,0,NULL,NULL,1,'2026-05-25 00:21:26','2026-05-26 00:21:26');
/*!40000 ALTER TABLE `skus` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `users`
--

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
INSERT INTO `users` VALUES ('user-001','site-001','admin','관리자','admin@aura.com','$2b$12$8Y6FlmX7x0ViMnlY.FnHJ..LgVEOTP3lX5D4uZVgvlQGcRly5zQGq','super_admin',1,1,'2026-05-25 14:45:01',NULL,'2026-05-23 16:58:29','2026-05-26 00:21:26'),('user-002','site-001','ops.hansa','한사랑 운영자','ops.hansa@aura.com','$2b$12$8Y6FlmX7x0ViMnlY.FnHJ..LgVEOTP3lX5D4uZVgvlQGcRly5zQGq','ops_manager',1,0,NULL,NULL,'2026-05-23 16:58:29','2026-05-26 00:21:26'),('user-003','site-002','field.365','365약국 현장','field.365@aura.com','$2b$12$8Y6FlmX7x0ViMnlY.FnHJ..LgVEOTP3lX5D4uZVgvlQGcRly5zQGq','field_manager',1,0,NULL,NULL,'2026-05-23 16:58:29','2026-05-26 00:21:26'),('user-004','site-001','ai.monitor','AI 모니터','ai.monitor@aura.com','$2b$12$8Y6FlmX7x0ViMnlY.FnHJ..LgVEOTP3lX5D4uZVgvlQGcRly5zQGq','ai_monitor',1,0,NULL,NULL,'2026-05-23 16:58:29','2026-05-26 00:21:26');
/*!40000 ALTER TABLE `users` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `zone_permissions`
--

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
INSERT INTO `zone_permissions` VALUES (1,'user-003','zone-C','user-001','2026-05-23 16:58:29'),(2,'user-003','zone-D','user-001','2026-05-23 16:58:29');
/*!40000 ALTER TABLE `zone_permissions` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `zones`
--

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
INSERT INTO `zones` VALUES ('zone-A','site-001','Zone A','처방약 구역',NULL,NULL,NULL,NULL,NULL,1,'2026-05-23 16:58:29','2026-05-26 00:21:26'),('zone-B','site-001','Zone B','OTC 구역',NULL,NULL,NULL,NULL,NULL,1,'2026-05-23 16:58:29','2026-05-26 00:21:26'),('zone-C','site-002','Zone C','종합약 구역',NULL,NULL,NULL,NULL,NULL,1,'2026-05-23 16:58:29','2026-05-26 00:21:26'),('zone-C-001','site-001','Zone C','비타민·영양 구역',NULL,NULL,NULL,NULL,NULL,1,'2026-05-25 14:43:00','2026-05-26 00:21:26'),('zone-D','site-002','Zone D','비타민·기타 구역',NULL,NULL,NULL,NULL,NULL,1,'2026-05-23 16:58:29','2026-05-26 00:21:26');
/*!40000 ALTER TABLE `zones` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Dumping routines for database 'aura'
--
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-05-25 15:27:40
