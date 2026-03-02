-- MySQL dump 10.13  Distrib 8.0.34, for Win64 (x86_64)
--
-- Host: localhost    Database: aimall
-- ------------------------------------------------------
-- Server version	8.0.34

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `oms_cart`
--

DROP TABLE IF EXISTS `oms_cart`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `oms_cart` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '购物车ID',
  `user_id` bigint NOT NULL COMMENT '用户ID',
  `product_id` bigint NOT NULL COMMENT '商品ID',
  `product_name` varchar(256) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '商品名称',
  `product_pic` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '商品图片',
  `product_brand` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '商品品牌',
  `product_price` decimal(10,2) NOT NULL COMMENT '商品价格',
  `quantity` int DEFAULT '1' COMMENT '商品数量',
  `selected` tinyint DEFAULT '1' COMMENT '是否选中：0-未选中，1-选中',
  `create_time` datetime DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_user_product` (`user_id`,`product_id`)
) ENGINE=InnoDB AUTO_INCREMENT=11 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='购物车表';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `oms_cart`
--

LOCK TABLES `oms_cart` WRITE;
/*!40000 ALTER TABLE `oms_cart` DISABLE KEYS */;
INSERT INTO `oms_cart` VALUES (1,1,1,'iPhone 15 Pro Max 256GB','/pics/ip15pm.jpg','Apple',9999.00,1,1,'2026-02-27 11:04:21','2026-02-27 11:04:21'),(2,1,16,'兰蔻小黑瓶精华肌底液','/pics/lancome.jpg','兰蔻',1080.00,2,1,'2026-02-27 11:04:21','2026-02-27 11:04:21'),(3,2,3,'华为Mate 60 Pro 512GB','/pics/mate60.jpg','华为',6999.00,1,1,'2026-02-27 11:04:21','2026-02-27 11:04:21'),(4,2,11,'Nike Air Max 270','/pics/airmax.jpg','Nike',899.00,1,0,'2026-02-27 11:04:21','2026-02-27 11:04:21'),(5,3,4,'小米14 Pro 256GB','/pics/mi14.jpg','小米',4999.00,1,1,'2026-02-27 11:04:21','2026-02-27 11:04:21'),(6,3,19,'三只松鼠每日坚果750g','/pics/nuts.jpg','三只松鼠',139.00,3,1,'2026-02-27 11:04:21','2026-02-27 11:04:21'),(7,10,22,'测试专用手机 华为Mate 60 Pro','/pics/test_huawei.jpg','华为',6999.00,1,1,'2026-02-27 11:29:26','2026-02-27 11:29:26'),(8,10,28,'测试护肤品套装','/pics/test_beauty.jpg','测试品牌',299.00,2,1,'2026-02-27 11:29:26','2026-02-27 11:29:26'),(9,11,24,'iPhone 15 Pro 测试款','/pics/test_iphone.jpg','Apple',9999.00,1,1,'2026-02-27 11:29:26','2026-02-27 11:29:26'),(10,11,25,'测试智能手表 Pro','/pics/test_watch.jpg','测试品牌',299.00,1,0,'2026-02-27 11:29:26','2026-02-27 11:29:26');
/*!40000 ALTER TABLE `oms_cart` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `oms_order`
--

DROP TABLE IF EXISTS `oms_order`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `oms_order` (
  `order_id` bigint NOT NULL COMMENT '订单ID',
  `user_id` bigint NOT NULL COMMENT '用户ID',
  `order_sn` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '订单编号',
  `total_amount` decimal(10,2) NOT NULL DEFAULT '0.00' COMMENT '订单总金额',
  `pay_amount` decimal(10,2) NOT NULL DEFAULT '0.00' COMMENT '实际支付金额',
  `freight_amount` decimal(10,2) NOT NULL DEFAULT '0.00' COMMENT '运费金额',
  `coupon_amount` decimal(10,2) NOT NULL DEFAULT '0.00' COMMENT '优惠券抵扣',
  `order_status` tinyint NOT NULL DEFAULT '0' COMMENT '订单状态：0-待支付，1-待发货，2-已发货，3-已完成，4-已关闭',
  `pay_type` tinyint DEFAULT NULL COMMENT '支付方式：1-支付宝，2-微信',
  `receiver_name` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '收货人',
  `receiver_phone` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '收货电话',
  `receiver_province` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '省',
  `receiver_city` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '市',
  `receiver_region` varchar(32) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '区',
  `receiver_detail_address` varchar(256) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '详细地址',
  `note` varchar(512) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '订单备注',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `payment_time` datetime DEFAULT NULL COMMENT '支付时间',
  `delivery_time` datetime DEFAULT NULL COMMENT '发货时间',
  `receive_time` datetime DEFAULT NULL COMMENT '收货时间',
  `modify_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '修改时间',
  PRIMARY KEY (`order_id`),
  UNIQUE KEY `order_sn` (`order_sn`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='订单表';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `oms_order`
--

LOCK TABLES `oms_order` WRITE;
/*!40000 ALTER TABLE `oms_order` DISABLE KEYS */;
INSERT INTO `oms_order` VALUES (10001,1,'ORD20250227001',1080.00,1080.00,0.00,0.00,3,2,'张三','13800138001','北京市','北京市','朝阳区','朝阳区某某小区1号楼101','请尽快发货','2025-02-25 10:30:00','2025-02-25 10:35:00',NULL,NULL,'2026-02-27 11:04:21'),(10002,2,'ORD20250227002',7898.00,7898.00,0.00,0.00,1,1,'李四','13800138002','上海市','上海市','浦东新区','浦东新区某某路123号','工作日配送','2025-02-26 14:20:00','2025-02-26 14:25:00',NULL,NULL,'2026-02-27 11:04:21'),(10003,3,'ORD20250227003',516.00,516.00,0.00,0.00,0,NULL,'王五','13800138003','广东省','深圳市','南山区','南山区科技园某某大厦','','2025-02-27 09:15:00',NULL,NULL,NULL,'2026-02-27 11:04:21'),(10004,4,'ORD20250227004',1499.00,1499.00,0.00,0.00,2,2,'赵六','13800138004','广东省','广州市','天河区','天河区某某街道456号','','2025-02-24 16:40:00','2025-02-24 16:42:00',NULL,NULL,'2026-02-27 11:04:21'),(10005,10,'TEST_ORD_001',6999.00,6999.00,0.00,0.00,3,2,'智能体测试用户','13900139000','北京市','北京市','朝阳区','朝阳区测试小区1号楼101','AI智能体测试订单','2025-02-27 10:00:00','2025-02-27 10:05:00',NULL,NULL,'2026-02-27 11:29:26'),(10006,10,'TEST_ORD_002',499.00,499.00,0.00,0.00,1,1,'智能体测试用户','13900139000','北京市','北京市','朝阳区','朝阳区测试小区1号楼101','测试订单待发货','2025-02-27 11:30:00','2025-02-27 11:35:00',NULL,NULL,'2026-02-27 11:29:26'),(10007,10,'TEST_ORD_003',8998.00,8998.00,0.00,0.00,0,NULL,'智能体测试用户','13900139000','北京市','北京市','朝阳区','朝阳区测试小区1号楼101','测试订单待支付','2025-02-27 12:00:00',NULL,NULL,NULL,'2026-02-27 11:29:26'),(10008,11,'TEST_ORD_004',9999.00,9999.00,0.00,0.00,3,2,'VIP测试用户','13900139001','上海市','上海市','浦东新区','浦东新区测试路123号','VIP用户测试订单','2025-02-26 15:00:00','2025-02-26 15:10:00',NULL,NULL,'2026-02-27 11:29:26'),(10009,11,'TEST_ORD_005',14998.00,14998.00,0.00,0.00,2,2,'VIP测试用户','13900139001','上海市','上海市','浦东新区','浦东新区测试路123号','VIP用户测试订单已发货','2025-02-25 09:00:00','2025-02-25 09:05:00',NULL,NULL,'2026-02-27 11:29:26');
/*!40000 ALTER TABLE `oms_order` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `oms_order_item`
--

DROP TABLE IF EXISTS `oms_order_item`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `oms_order_item` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `order_id` bigint NOT NULL COMMENT '订单ID',
  `product_id` bigint NOT NULL COMMENT '商品ID',
  `product_name` varchar(256) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '商品名称',
  `product_pic` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '商品图片',
  `product_brand` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '商品品牌',
  `product_price` decimal(10,2) NOT NULL COMMENT '商品价格',
  `product_quantity` int NOT NULL COMMENT '商品数量',
  `real_amount` decimal(10,2) NOT NULL COMMENT '商品实付金额',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=14 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='订单商品表';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `oms_order_item`
--

LOCK TABLES `oms_order_item` WRITE;
/*!40000 ALTER TABLE `oms_order_item` DISABLE KEYS */;
INSERT INTO `oms_order_item` VALUES (1,10001,16,'兰蔻小黑瓶精华肌底液','/pics/lancome.jpg','兰蔻',1080.00,1,1080.00),(2,10002,3,'华为Mate 60 Pro 512GB','/pics/mate60.jpg','华为',6999.00,1,6999.00),(3,10002,7,'华为FreeBuds Pro 3','/pics/fbpro3.jpg','华为',899.00,1,899.00),(4,10003,19,'三只松鼠每日坚果750g','/pics/nuts.jpg','三只松鼠',139.00,3,417.00),(5,10003,21,'蒙牛特仑苏纯牛奶','/pics/milk.jpg','蒙牛',89.00,1,89.00),(6,10004,8,'AirPods Pro 2 USB-C','/pics/airpods.jpg','Apple',1699.00,1,1499.00),(7,10005,22,'测试专用手机 华为Mate 60 Pro','/pics/test_huawei.jpg','华为',6999.00,1,6999.00),(8,10006,25,'测试智能手表 Pro','/pics/test_watch.jpg','测试品牌',299.00,1,299.00),(9,10006,26,'测试蓝牙耳机 降噪版','/pics/test_audio.jpg','测试品牌',199.00,1,199.00),(10,10007,23,'测试商品小米14 Pro','/pics/test_xiaomi.jpg','小米',4999.00,1,4999.00),(11,10007,27,'测试零食大礼包','/pics/test_food.jpg','测试品牌',99.00,1,99.00),(12,10008,24,'iPhone 15 Pro 测试款','/pics/test_iphone.jpg','Apple',9999.00,1,9999.00),(13,10009,23,'测试商品小米14 Pro','/pics/test_xiaomi.jpg','小米',4999.00,3,14998.00);
/*!40000 ALTER TABLE `oms_order_item` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `pms_brand`
--

DROP TABLE IF EXISTS `pms_brand`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `pms_brand` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '品牌ID',
  `name` varchar(100) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '品牌名称',
  `first_char` varchar(10) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '首字母',
  `logo` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '品牌logo',
  `big_pic` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '品牌大图',
  `brand_story` text COLLATE utf8mb4_unicode_ci COMMENT '品牌故事',
  `factory_status` tinyint DEFAULT '0' COMMENT '是否为品牌制造商：0-否，1-是',
  `show_status` tinyint DEFAULT '1' COMMENT '显示状态：0-不显示，1-显示',
  `product_count` int DEFAULT '0' COMMENT '产品数量',
  `comment_count` int DEFAULT '0' COMMENT '评论数量',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=9 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='品牌表';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `pms_brand`
--

LOCK TABLES `pms_brand` WRITE;
/*!40000 ALTER TABLE `pms_brand` DISABLE KEYS */;
INSERT INTO `pms_brand` VALUES (1,'Apple','A',NULL,NULL,NULL,0,1,5,0),(2,'华为','H',NULL,NULL,NULL,0,1,4,0),(3,'小米','X',NULL,NULL,NULL,0,1,4,0),(4,'耐克','N',NULL,NULL,NULL,0,1,6,0),(5,'阿迪达斯','A',NULL,NULL,NULL,0,1,5,0),(6,'优衣库','Y',NULL,NULL,NULL,0,1,4,0),(7,'兰蔻','L',NULL,NULL,NULL,0,1,3,0),(8,'雅诗兰黛','Y',NULL,NULL,NULL,0,1,3,0);
/*!40000 ALTER TABLE `pms_brand` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `pms_category`
--

DROP TABLE IF EXISTS `pms_category`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `pms_category` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '分类ID',
  `parent_id` bigint DEFAULT '0' COMMENT '父分类ID',
  `name` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '分类名称',
  `level` tinyint NOT NULL COMMENT '分类层级：0-一级，1-二级',
  `product_count` int DEFAULT '0' COMMENT '商品数量',
  `product_unit` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '商品单位',
  `show_status` tinyint DEFAULT '1' COMMENT '显示状态：0-不显示，1-显示',
  `sort_order` int DEFAULT '0' COMMENT '排序',
  `icon` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '图标',
  `keywords` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '关键词',
  `description` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '描述',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=24 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='商品分类表';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `pms_category`
--

LOCK TABLES `pms_category` WRITE;
/*!40000 ALTER TABLE `pms_category` DISABLE KEYS */;
INSERT INTO `pms_category` VALUES (1,0,'数码电器',0,15,NULL,1,1,NULL,NULL,NULL),(2,0,'服装鞋包',0,20,NULL,1,2,NULL,NULL,NULL),(3,0,'食品生鲜',0,18,NULL,1,3,NULL,NULL,NULL),(4,0,'美妆护肤',0,12,NULL,1,4,NULL,NULL,NULL),(5,0,'家居生活',0,10,NULL,1,5,NULL,NULL,NULL),(11,1,'手机',1,5,NULL,1,1,NULL,NULL,NULL),(12,1,'电脑',1,4,NULL,1,2,NULL,NULL,NULL),(13,1,'耳机',1,3,NULL,1,3,NULL,NULL,NULL),(14,1,'智能穿戴',1,3,NULL,1,4,NULL,NULL,NULL),(21,2,'男装',1,8,NULL,1,1,NULL,NULL,NULL),(22,2,'女装',1,8,NULL,1,2,NULL,NULL,NULL),(23,2,'鞋靴',1,4,NULL,1,3,NULL,NULL,NULL);
/*!40000 ALTER TABLE `pms_category` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `pms_comment`
--

DROP TABLE IF EXISTS `pms_comment`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `pms_comment` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '评论ID',
  `product_id` bigint NOT NULL COMMENT '商品ID',
  `user_id` bigint NOT NULL COMMENT '用户ID',
  `user_name` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '用户名',
  `user_avatar` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '用户头像',
  `order_id` bigint DEFAULT NULL COMMENT '订单ID',
  `star` tinyint NOT NULL COMMENT '评分：1-5星',
  `content` varchar(1000) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '评论内容',
  `pics` varchar(3000) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '评论图片',
  `create_time` datetime DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=8 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='商品评论表';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `pms_comment`
--

LOCK TABLES `pms_comment` WRITE;
/*!40000 ALTER TABLE `pms_comment` DISABLE KEYS */;
INSERT INTO `pms_comment` VALUES (1,16,1,'testuser',NULL,10001,5,'非常好的精华，吸收很快，用完皮肤很滋润，会继续回购！',NULL,'2025-02-26 10:00:00'),(2,3,2,'alice',NULL,10002,5,'华为Mate60 Pro太棒了！卫星通话功能在户外很有用，拍照也很清晰。',NULL,'2025-02-26 15:00:00'),(3,7,2,'alice',NULL,10002,4,'耳机音质不错，降噪效果很好，就是长时间戴有点热。',NULL,'2025-02-26 15:05:00'),(4,8,4,'charlie',NULL,10004,5,'AirPods Pro 2升级版，音质和降噪都有提升，很满意！',NULL,'2025-02-25 11:00:00'),(5,22,10,'agent_test_user',NULL,10005,5,'这是测试商品，功能非常好，卫星通话很实用！',NULL,'2025-02-27 13:00:00'),(6,25,10,'agent_test_user',NULL,10006,4,'测试智能手表很不错，健康监测功能很全面，推荐购买！',NULL,'2025-02-27 14:00:00'),(7,24,11,'vip_test_user',NULL,10008,5,'iPhone 15 Pro测试款非常棒，A17 Pro芯片性能强大，钛金属边框很有质感！',NULL,'2025-02-26 16:00:00');
/*!40000 ALTER TABLE `pms_comment` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `pms_product`
--

DROP TABLE IF EXISTS `pms_product`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `pms_product` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '商品ID',
  `brand_id` bigint DEFAULT NULL COMMENT '品牌ID',
  `product_category_id` bigint DEFAULT NULL COMMENT '商品分类ID',
  `product_name` varchar(256) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '商品名称',
  `product_sn` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '商品货号',
  `price` decimal(10,2) NOT NULL COMMENT '商品价格',
  `original_price` decimal(10,2) DEFAULT NULL COMMENT '原价',
  `stock` int DEFAULT '0' COMMENT '库存',
  `low_stock` int DEFAULT '0' COMMENT '低库存预警值',
  `sales` int DEFAULT '0' COMMENT '销量',
  `sort_order` int DEFAULT '0' COMMENT '排序',
  `pic` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '商品主图',
  `album_pics` varchar(3000) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '商品图片列表',
  `detail_html` text COLLATE utf8mb4_unicode_ci COMMENT '商品详情HTML',
  `detail_mobile_html` text COLLATE utf8mb4_unicode_ci COMMENT '移动端商品详情HTML',
  `keywords` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT 'SEO关键词',
  `name_keywords` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '名称关键词',
  `sell_point` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '商品卖点',
  `description` text COLLATE utf8mb4_unicode_ci COMMENT '商品描述',
  `product_unit` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '商品单位',
  `weight` decimal(10,2) DEFAULT NULL COMMENT '商品重量',
  `preview_status` tinyint DEFAULT '0' COMMENT '是否为预告商品：0-否，1-是',
  `service_ids` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '以逗号分隔的商品服务：1-无忧退货，2-快速退款，3-免费邮寄',
  `new_status` tinyint DEFAULT '0' COMMENT '是否为新品：0-否，1-是',
  `recommend_status` tinyint DEFAULT '0' COMMENT '是否推荐：0-否，1-是',
  `verify_status` tinyint DEFAULT '0' COMMENT '审核状态：0-未审核，1-审核通过',
  `gift_point` int DEFAULT '0' COMMENT '赠送积分',
  `gift_growth` int DEFAULT '0' COMMENT '赠送成长值',
  `use_point_limit` int DEFAULT '0' COMMENT '限制使用的积分数',
  `publish_status` tinyint DEFAULT '0' COMMENT '上架状态：0-未上架，1-已上架',
  `create_time` datetime DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_time` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` tinyint DEFAULT '0' COMMENT '删除标记：0-未删除，1-已删除',
  PRIMARY KEY (`id`),
  UNIQUE KEY `product_sn` (`product_sn`)
) ENGINE=InnoDB AUTO_INCREMENT=29 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='商品表';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `pms_product`
--

LOCK TABLES `pms_product` WRITE;
/*!40000 ALTER TABLE `pms_product` DISABLE KEYS */;
INSERT INTO `pms_product` VALUES (1,1,11,'iPhone 15 Pro Max 256GB','IP15PM256',9999.00,10999.00,100,0,156,1,NULL,NULL,NULL,NULL,'苹果 iPhone 5G手机',NULL,'A17 Pro芯片/钛金属边框/Action Button',NULL,NULL,NULL,0,NULL,1,1,0,0,0,0,1,'2026-02-27 11:04:21','2026-02-27 11:04:21',0),(2,1,11,'iPhone 15 128GB','IP15128',5999.00,6999.00,200,0,234,2,NULL,NULL,NULL,NULL,'苹果 iPhone 5G手机',NULL,'A16仿生芯片/USB-C接口/灵动岛',NULL,NULL,NULL,0,NULL,1,1,0,0,0,0,1,'2026-02-27 11:04:21','2026-02-27 11:04:21',0),(3,2,11,'华为Mate 60 Pro 512GB','HWM60P512',6999.00,7999.00,150,0,312,3,NULL,NULL,NULL,NULL,'华为 5G手机 卫星通话',NULL,'卫星通信/昆仑玻璃/鸿蒙4.0',NULL,NULL,NULL,0,NULL,1,1,0,0,0,0,1,'2026-02-27 11:04:21','2026-02-27 11:04:21',0),(4,3,11,'小米14 Pro 256GB','MI14P256',4999.00,5499.00,180,0,189,4,NULL,NULL,NULL,NULL,'小米 5G手机 徕卡影像',NULL,'骁龙8Gen3/徕卡光学/2K屏幕',NULL,NULL,NULL,0,NULL,1,1,0,0,0,0,1,'2026-02-27 11:04:21','2026-02-27 11:04:21',0),(5,1,12,'MacBook Pro 14寸 M3','MBP14M3',14999.00,16999.00,50,0,67,5,NULL,NULL,NULL,NULL,'苹果笔记本电脑 专业办公',NULL,'M3芯片/18小时续航/Liquid视网膜XDR屏',NULL,NULL,NULL,0,NULL,1,1,0,0,0,0,1,'2026-02-27 11:04:21','2026-02-27 11:04:21',0),(6,3,12,'小米笔记本Pro 15 2024','MIBP1524',5999.00,6499.00,80,0,45,6,NULL,NULL,NULL,NULL,'小米笔记本 游戏本',NULL,'i9-14900HX/3.2K 165Hz屏/RTX4060',NULL,NULL,NULL,0,NULL,0,1,0,0,0,0,1,'2026-02-27 11:04:21','2026-02-27 11:04:21',0),(7,2,13,'华为FreeBuds Pro 3','HWFBP3',1199.00,1399.00,300,0,567,7,NULL,NULL,NULL,NULL,'华为蓝牙耳机 降噪',NULL,'智慧动态降噪/CD级无损音质',NULL,NULL,NULL,0,NULL,0,1,0,0,0,0,1,'2026-02-27 11:04:21','2026-02-27 11:04:21',0),(8,1,13,'AirPods Pro 2 USB-C','APP2USBC',1699.00,1899.00,250,0,892,8,NULL,NULL,NULL,NULL,'苹果耳机 降噪',NULL,'主动降噪/自适应通透模式/空间音频',NULL,NULL,NULL,0,NULL,0,1,0,0,0,0,1,'2026-02-27 11:04:21','2026-02-27 11:04:21',0),(9,3,14,'小米手环8 Pro','MIB8P',399.00,449.00,500,0,1245,9,NULL,NULL,NULL,NULL,'小米智能手环 运动健康',NULL,'1.74英寸AMOLED屏/独立GNSS/15天续航',NULL,NULL,NULL,0,NULL,0,1,0,0,0,0,1,'2026-02-27 11:04:21','2026-02-27 11:04:21',0),(10,2,14,'华为Watch GT 4','HWWGT4',1488.00,1688.00,150,0,234,10,NULL,NULL,NULL,NULL,'华为智能手表 运动',NULL,'科学运动监测/健康管理/14天续航',NULL,NULL,NULL,0,NULL,1,0,0,0,0,0,1,'2026-02-27 11:04:21','2026-02-27 11:04:21',0),(11,4,21,'Nike Air Max 270','NKAM270',899.00,1099.00,200,0,456,11,NULL,NULL,NULL,NULL,'耐克 运动鞋 男鞋',NULL,'气垫缓震/透气网面/时尚百搭',NULL,NULL,NULL,0,NULL,0,1,0,0,0,0,1,'2026-02-27 11:04:21','2026-02-27 11:04:21',0),(12,5,21,'Adidas Ultraboost Light','ADUBL',1099.00,1299.00,180,0,234,12,NULL,NULL,NULL,NULL,'阿迪达斯 跑鞋',NULL,'轻量化设计/Boost中底/能量回馈',NULL,NULL,NULL,0,NULL,1,1,0,0,0,0,1,'2026-02-27 11:04:21','2026-02-27 11:04:21',0),(13,6,22,'优衣库摇粒绒拉链衫','UQYRL',199.00,249.00,500,0,1567,13,NULL,NULL,NULL,NULL,'优衣库 外套 男装女装',NULL,'轻便保暖/多色可选/舒适亲肤',NULL,NULL,NULL,0,NULL,0,0,0,0,0,0,1,'2026-02-27 11:04:21','2026-02-27 11:04:21',0),(14,4,22,'Nike Sportswear Club','NKSC',299.00,349.00,300,0,890,14,NULL,NULL,NULL,NULL,'耐克 卫衣 女装',NULL,'经典连帽/柔软棉质/休闲百搭',NULL,NULL,NULL,0,NULL,0,1,0,0,0,0,1,'2026-02-27 11:04:21','2026-02-27 11:04:21',0),(15,5,23,'Adidas Stan Smith','ADSS',699.00,799.00,250,0,567,15,NULL,NULL,NULL,NULL,'阿迪达斯 休闲鞋',NULL,'经典小白鞋/皮革鞋面/休闲舒适',NULL,NULL,NULL,0,NULL,0,0,0,0,0,0,1,'2026-02-27 11:04:21','2026-02-27 11:04:21',0),(16,7,4,'兰蔻小黑瓶精华肌底液','LCXHP',1080.00,1280.00,200,0,1123,16,NULL,NULL,NULL,NULL,'兰蔻 精华液 护肤',NULL,'修护肌底/淡化细纹/紧致肌肤',NULL,NULL,NULL,0,NULL,0,1,0,0,0,0,1,'2026-02-27 11:04:21','2026-02-27 11:04:21',0),(17,8,4,'雅诗兰黛小棕瓶精华','YSLDXHZ',980.00,1150.00,180,0,1567,17,NULL,NULL,NULL,NULL,'雅诗兰黛 精华液',NULL,'修护防护/淡纹抗氧化/夜间修护',NULL,NULL,NULL,0,NULL,0,1,0,0,0,0,1,'2026-02-27 11:04:21','2026-02-27 11:04:21',0),(18,7,4,'兰蔻极光水','LCJGS',495.00,595.00,300,0,2345,18,NULL,NULL,NULL,NULL,'兰蔻 爽肤水',NULL,'温和去角质/提亮肤色/收缩毛孔',NULL,NULL,NULL,0,NULL,1,1,0,0,0,0,1,'2026-02-27 11:04:21','2026-02-27 11:04:21',0),(19,0,3,'三只松鼠每日坚果750g','SZSMR',139.00,169.00,600,0,3421,19,NULL,NULL,NULL,NULL,'三只松鼠 坚果零食',NULL,'30日装/科学配比/营养均衡',NULL,NULL,NULL,0,NULL,0,0,0,0,0,0,1,'2026-02-27 11:04:21','2026-02-27 11:04:21',0),(20,0,3,'百草味芒果干500g','BCWMG',49.90,59.90,800,0,4567,20,NULL,NULL,NULL,NULL,'百草味 水果干',NULL,'精选大厚肉/酸甜可口/独立包装',NULL,NULL,NULL,0,NULL,0,0,0,0,0,0,1,'2026-02-27 11:04:21','2026-02-27 11:04:21',0),(21,0,3,'蒙牛特仑苏纯牛奶250ml*24','MNTLS',89.00,99.00,1000,0,5678,21,NULL,NULL,NULL,NULL,'蒙牛 牛奶',NULL,'3.6g优质乳蛋白/125ml源奶',NULL,NULL,NULL,0,NULL,0,0,0,0,0,0,1,'2026-02-27 11:04:21','2026-02-27 11:04:21',0),(22,2,11,'测试专用手机 华为Mate 60 Pro','TEST_PHONE_001',6999.00,7999.00,50,0,10,100,NULL,NULL,NULL,NULL,'华为 手机 测试 5G',NULL,'测试商品/卫星通信/昆仑玻璃',NULL,NULL,NULL,0,NULL,1,1,0,0,0,0,1,'2026-02-27 11:29:26','2026-02-27 11:29:26',0),(23,3,11,'测试商品小米14 Pro','TEST_PHONE_002',4999.00,5499.00,50,0,5,101,NULL,NULL,NULL,NULL,'小米 手机 测试 徕卡',NULL,'测试商品/骁龙8Gen3/徕卡光学',NULL,NULL,NULL,0,NULL,1,1,0,0,0,0,1,'2026-02-27 11:29:26','2026-02-27 11:29:26',0),(24,1,11,'iPhone 15 Pro 测试款','TEST_PHONE_003',9999.00,10999.00,30,0,3,102,NULL,NULL,NULL,NULL,'苹果 iPhone 测试 5G',NULL,'测试商品/A17 Pro芯片/钛金属',NULL,NULL,NULL,0,NULL,1,1,0,0,0,0,1,'2026-02-27 11:29:26','2026-02-27 11:29:26',0),(25,0,11,'测试智能手表 Pro','TEST_WATCH_001',299.00,399.00,100,0,20,103,NULL,NULL,NULL,NULL,'测试 智能手表 运动',NULL,'测试商品/健康监测/运动追踪',NULL,NULL,NULL,0,NULL,0,1,0,0,0,0,1,'2026-02-27 11:29:26','2026-02-27 11:29:26',0),(26,0,13,'测试蓝牙耳机 降噪版','TEST_AUDIO_001',199.00,299.00,200,0,30,104,NULL,NULL,NULL,NULL,'测试 耳机 降噪 蓝牙',NULL,'测试商品/主动降噪/长续航',NULL,NULL,NULL,0,NULL,0,1,0,0,0,0,1,'2026-02-27 11:29:26','2026-02-27 11:29:26',0),(27,0,3,'测试零食大礼包','TEST_FOOD_001',99.00,149.00,500,0,50,105,NULL,NULL,NULL,NULL,'测试 零食 食品',NULL,'测试商品/多种零食/组合优惠',NULL,NULL,NULL,0,NULL,0,0,0,0,0,0,1,'2026-02-27 11:29:26','2026-02-27 11:29:26',0),(28,0,4,'测试护肤品套装','TEST_BEAUTY_001',299.00,399.00,150,0,15,106,NULL,NULL,NULL,NULL,'测试 护肤品 美妆',NULL,'测试商品/补水保湿/温和护肤',NULL,NULL,NULL,0,NULL,1,0,0,0,0,0,1,'2026-02-27 11:29:26','2026-02-27 11:29:26',0);
/*!40000 ALTER TABLE `pms_product` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `sms_coupon`
--

DROP TABLE IF EXISTS `sms_coupon`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `sms_coupon` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '优惠券ID',
  `type` tinyint NOT NULL COMMENT '类型：0-满减券，1-折扣券，2-立减券',
  `name` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '优惠券名称',
  `platform` tinyint DEFAULT '0' COMMENT '使用平台：0-全平台，1-PC，2-APP',
  `amount` decimal(10,2) DEFAULT NULL COMMENT '金额',
  `discount` decimal(3,2) DEFAULT NULL COMMENT '折扣',
  `min_amount` decimal(10,2) DEFAULT '0.00' COMMENT '最低使用金额',
  `total_count` int NOT NULL DEFAULT '0' COMMENT '发行数量',
  `receive_count` int DEFAULT '0' COMMENT '已领取数量',
  `use_count` int DEFAULT '0' COMMENT '已使用数量',
  `enable_time` datetime DEFAULT NULL COMMENT '可以领取的时间',
  `end_time` datetime DEFAULT NULL COMMENT '结束使用的时间',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='优惠券表';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `sms_coupon`
--

LOCK TABLES `sms_coupon` WRITE;
/*!40000 ALTER TABLE `sms_coupon` DISABLE KEYS */;
INSERT INTO `sms_coupon` VALUES (1,0,'满100减10元优惠券',0,10.00,NULL,100.00,1000,234,56,'2025-02-01 00:00:00','2025-12-31 23:59:59'),(2,0,'满500减50元优惠券',0,50.00,NULL,500.00,500,123,34,'2025-02-01 00:00:00','2025-12-31 23:59:59'),(3,1,'9折优惠券',0,NULL,0.90,100.00,800,345,67,'2025-02-01 00:00:00','2025-12-31 23:59:59'),(4,2,'新用户立减20元券',0,20.00,NULL,50.00,2000,567,189,'2025-02-01 00:00:00','2025-06-30 23:59:59');
/*!40000 ALTER TABLE `sms_coupon` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `sms_coupon_history`
--

DROP TABLE IF EXISTS `sms_coupon_history`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `sms_coupon_history` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT 'ID',
  `coupon_id` bigint NOT NULL COMMENT '优惠券ID',
  `user_id` bigint NOT NULL COMMENT '用户ID',
  `order_id` bigint DEFAULT NULL COMMENT '订单ID',
  `status` tinyint DEFAULT '0' COMMENT '状态：0-未使用，1-已使用，2-已过期',
  `receive_time` datetime DEFAULT CURRENT_TIMESTAMP COMMENT '领取时间',
  `use_time` datetime DEFAULT NULL COMMENT '使用时间',
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=6 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户优惠券记录表';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `sms_coupon_history`
--

LOCK TABLES `sms_coupon_history` WRITE;
/*!40000 ALTER TABLE `sms_coupon_history` DISABLE KEYS */;
INSERT INTO `sms_coupon_history` VALUES (1,1,1,10001,1,'2025-02-20 10:00:00','2025-02-25 10:35:00'),(2,2,2,10002,1,'2025-02-21 14:00:00','2025-02-26 14:25:00'),(3,3,2,NULL,0,'2025-02-22 09:00:00',NULL),(4,4,1,NULL,0,'2025-02-23 11:00:00',NULL),(5,4,3,NULL,0,'2025-02-24 16:00:00',NULL);
/*!40000 ALTER TABLE `sms_coupon_history` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `ums_member`
--

DROP TABLE IF EXISTS `ums_member`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `ums_member` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '会员ID',
  `member_level_id` bigint DEFAULT '1' COMMENT '会员等级ID',
  `username` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '用户名',
  `password` varchar(64) COLLATE utf8mb4_unicode_ci NOT NULL COMMENT '密码',
  `nickname` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '昵称',
  `phone` varchar(20) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '手机号',
  `email` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '邮箱',
  `avatar` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '头像',
  `gender` tinyint DEFAULT '0' COMMENT '性别：0-未知，1-男，2-女',
  `birthday` date DEFAULT NULL COMMENT '生日',
  `city` varchar(64) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '所在城市',
  `job` varchar(100) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '职业',
  `sign` varchar(255) COLLATE utf8mb4_unicode_ci DEFAULT NULL COMMENT '个性签名',
  `source_type` tinyint DEFAULT '0' COMMENT '来源：0-PC，1-APP，2-微信',
  `integration` int DEFAULT '0' COMMENT '积分',
  `growth` int DEFAULT '0' COMMENT '成长值',
  `status` tinyint DEFAULT '1' COMMENT '状态：0-禁用，1-启用',
  `create_time` datetime DEFAULT CURRENT_TIMESTAMP COMMENT '注册时间',
  `login_time` datetime DEFAULT NULL COMMENT '最后登录时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `username` (`username`)
) ENGINE=InnoDB AUTO_INCREMENT=12 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='用户表';
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `ums_member`
--

LOCK TABLES `ums_member` WRITE;
/*!40000 ALTER TABLE `ums_member` DISABLE KEYS */;
INSERT INTO `ums_member` VALUES (1,1,'testuser','$2a$10$N.zmdr9k7uOCQb376NoUnuTJ8iAt6Z5EHsM8lE9lBOsl7iAt6Z5EH','测试用户','13800138001','test@aimall.com',NULL,1,NULL,'北京',NULL,NULL,0,1000,500,1,'2026-02-27 11:04:21',NULL),(2,1,'alice','$2a$10$N.zmdr9k7uOCQb376NoUnuTJ8iAt6Z5EHsM8lE9lBOsl7iAt6Z5EH','爱丽丝','13800138002','alice@aimall.com',NULL,2,NULL,'上海',NULL,NULL,0,2000,800,1,'2026-02-27 11:04:21',NULL),(3,1,'bob','$2a$10$N.zmdr9k7uOCQb376NoUnuTJ8iAt6Z5EHsM8lE9lBOsl7iAt6Z5EH','鲍勃','13800138003','bob@aimall.com',NULL,1,NULL,'深圳',NULL,NULL,0,1500,600,1,'2026-02-27 11:04:21',NULL),(4,1,'charlie','$2a$10$N.zmdr9k7uOCQb376NoUnuTJ8iAt6Z5EHsM8lE9lBOsl7iAt6Z5EH','查理','13800138004','charlie@aimall.com',NULL,1,NULL,'广州',NULL,NULL,0,800,400,1,'2026-02-27 11:04:21',NULL),(5,1,'diana','$2a$10$N.zmdr9k7uOCQb376NoUnuTJ8iAt6Z5EHsM8lE9lBOsl7iAt6Z5EH','戴安娜','13800138005','diana@aimall.com',NULL,2,NULL,'杭州',NULL,NULL,0,3000,1200,1,'2026-02-27 11:04:21',NULL),(10,1,'agent_test_user','$2a$10$N.zmdr9k7uOCQb376NoUnuTJ8iAt6Z5EHsM8lE9lBOsl7iAt6Z5EH','智能体测试用户','13900139000','agent_test@aimall.com',NULL,1,NULL,'北京',NULL,NULL,0,5000,2000,1,'2026-02-27 11:29:26',NULL),(11,1,'vip_test_user','$2a$10$N.zmdr9k7uOCQb376NoUnuTJ8iAt6Z5EHsM8lE9lBOsl7iAt6Z5EH','VIP测试用户','13900139001','vip_test@aimall.com',NULL,2,NULL,'上海',NULL,NULL,0,10000,5000,1,'2026-02-27 11:29:26',NULL);
/*!40000 ALTER TABLE `ums_member` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Dumping events for database 'aimall'
--

--
-- Dumping routines for database 'aimall'
--
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-03-02 17:50:02
