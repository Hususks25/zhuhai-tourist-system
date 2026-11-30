USE zhuhai_tourism_db;

-- ==============================
-- 基础字典模块索引 region / resource_category / visitor
-- ==============================
CREATE INDEX idx_region_parent ON region(parent_id);
CREATE INDEX idx_visitor_user_id ON visitor(user_id);

-- ==============================
-- 文旅资源模块 tourism_resource / open_slot / tourism_activity
-- ==============================
CREATE INDEX idx_tourism_resource_category ON tourism_resource(category_id);
CREATE INDEX idx_tourism_resource_region ON tourism_resource(region_id);
CREATE INDEX idx_tourism_resource_score ON tourism_resource(avg_score);
CREATE INDEX idx_resource_status ON tourism_resource(status);
CREATE INDEX idx_open_slot_resource_date ON open_slot(resource_id, visit_date);
CREATE INDEX idx_open_slot_visit_date ON open_slot(visit_date);
CREATE INDEX idx_tourism_activity_resource ON tourism_activity(resource_id);
CREATE INDEX idx_tourism_activity_time ON tourism_activity(start_time, end_time);
CREATE INDEX idx_activity_status ON tourism_activity(status);

-- ==============================
-- 预约游览模块 reservation / verification_record / visit_record
-- ==============================
CREATE INDEX idx_reservation_visitor ON reservation(visitor_id);
CREATE INDEX idx_reservation_resource ON reservation(resource_id);
CREATE INDEX idx_reservation_status ON reservation(status);
CREATE INDEX idx_verification_reservation ON verification_record(reservation_id);
CREATE INDEX idx_verification_operator ON verification_record(operator_id);
CREATE INDEX idx_visit_record_reservation ON visit_record(reservation_id);
CREATE INDEX idx_visit_record_date ON visit_record(visit_date);

-- ==============================
-- 评价投诉模块 review / review_image / review_reply / complaint
-- ==============================
CREATE INDEX idx_review_resource ON review(resource_id);
CREATE INDEX idx_review_rating ON review(rating);
CREATE INDEX idx_review_time ON review(review_time);
CREATE INDEX idx_review_image_review ON review_image(review_id);
CREATE INDEX idx_review_reply_review ON review_reply(review_id);
CREATE INDEX idx_complaint_visitor ON complaint(visitor_id);
CREATE INDEX idx_complaint_resource ON complaint(resource_id);
CREATE INDEX idx_complaint_status ON complaint(status);
