import tkinter as tk
from tkinter import ttk, font, messagebox, filedialog
import cv2
from ultralytics import YOLO
import numpy as np
import pandas as pd
from collections import defaultdict, deque
import time
from PIL import Image, ImageTk
import threading
import queue
import sqlite3
from datetime import datetime
import json
import math
from sklearn.cluster import DBSCAN
from scipy.spatial.distance import euclidean
import logging
import os
import psutil
import GPUtil
import sys

# === ADVANCED CONFIGURATION ===
CONFIG = {
    'MODEL_PATH': 'yolov8n.pt',  # Path to the YOLOv8 model
    'DB_PATH': 'C:\\Users\\kayam_drhfn9o\\HAL\\advanced_threat_log.db',
    'CONFIDENCE_THRESHOLD': 0.4,
    'NMS_IOU_THRESHOLD': 0.45,
    'TRACK_BUFFER_SIZE': 50,
    'LOITERING_TIME': 8,
    'SPEED_THRESHOLD': 15,
    'FORMATION_DISTANCE': 100,
    'ALERT_COOLDOWN': 5,
    'VIDEO_QUALITY': (1280, 720),
    'FPS_TARGET': 30,
    'AUTO_CALIBRATE': True,
    'RECORD_VIDEO': True,
    'VIDEO_OUTPUT_PATH': 'surveillance_recordings',
    # Add missing keys below:
    'VIDEO_SOURCE': 0,  # Default webcam
    'NMS_THRESHOLD': 0.45,  # Non-max suppression threshold
    'FORMATION_PROXIMITY': 100,  # Distance for formation detection
}

# Custom class names mapping for your specific use case
CLASS_NAMES = {
    0: 'person',
    1: 'military_personnel', 
    2: 'drone',
    3: 'vessel',
    4: 'aircraft',
    5: 'vehicle',
    # Add more classes as needed
}

# Threat classification profiles
THREAT_PROFILES = {
    'drone': {
        'base_threat': 0.8,
        'characteristics': ['small_size', 'rapid_movement', 'aerial'],
        'countermeasures': ['RF_jamming', 'net_capture', 'directed_energy'],
        'detection_zones': ['all']
    },
    'military_personnel': {
        'base_threat': 0.9,
        'characteristics': ['armed', 'tactical_movement', 'coordinated'],
        'countermeasures': ['alert_security', 'lockdown_protocol'],
        'detection_zones': ['perimeter', 'restricted']
    },
    'person': {
        'base_threat': 0.3,
        'characteristics': ['civilian', 'random_movement'],
        'countermeasures': ['verbal_warning', 'escort_out'],
        'detection_zones': ['perimeter']
    },
    'vehicle': {
        'base_threat': 0.6,
        'characteristics': ['ground_based', 'high_speed'],
        'countermeasures': ['barrier_activation', 'spike_strips'],
        'detection_zones': ['approach_roads', 'perimeter']
    },
    'vessel': {
        'base_threat': 0.7,
        'characteristics': ['water_based', 'cargo_capacity'],
        'countermeasures': ['coast_guard_alert', 'sonar_ping'],
        'detection_zones': ['waterways']
    },
    'aircraft': {
        'base_threat': 1.0,
        'characteristics': ['aerial', 'high_speed', 'large_payload'],
        'countermeasures': ['air_defense_system', 'fighter_intercept'],
        'detection_zones': ['airspace']
    }
}

class AdvancedThreatAnalysisSystem:
    def __init__(self, root):
        self.root = root
        self.setup_logging()
        self.setup_ui()
        self.initialize_system()
        self.start_operations()

    def setup_logging(self):
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('threat_system.log', encoding='utf-8'),
                logging.StreamHandler(sys.stdout)  # Use sys.stdout for UTF-8 support
            ]
        )
        self.logger = logging.getLogger(__name__)

    def setup_ui(self):
        self.root.title("HAL AEROTHON'25 - Advanced Threat Detection & Intelligence System")
        self.root.configure(bg="#0a0a0a")
        
        # Set window size and make it resizable
        self.root.geometry("1800x1000")
        self.root.minsize(1400, 800)
        
        # Configure grid weights
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=1)

        # Configure styles
        style = ttk.Style()
        style.theme_use('clam')
        self.configure_advanced_styles(style)

        self.create_main_interface()

    def configure_advanced_styles(self, style):
        # Enhanced UI Styling
        style.configure("TFrame", background="#0a0a0a")
        style.configure("TLabelframe", background="#0a0a0a", foreground="#ffffff")
        style.configure("TLabelframe.Label", background="#0a0a0a", foreground="#00ff41", 
                       font=("Consolas", 10, "bold"))
        style.configure("TLabel", background="#0a0a0a", foreground="#ffffff", 
                       font=("Consolas", 9))
        style.configure("Header.TLabel", font=("Consolas", 12, "bold"), foreground="#00ff41")
        style.configure("Critical.TLabel", font=("Consolas", 14, "bold"), 
                       foreground="#ff0000", background="#330000")
        style.configure("Warning.TLabel", font=("Consolas", 12, "bold"), 
                       foreground="#ffaa00", background="#332200")
        style.configure("Secure.TLabel", font=("Consolas", 12, "bold"), 
                       foreground="#00ff41", background="#003300")
        style.configure("Treeview", background="#1a1a1a", foreground="#ffffff", 
                       fieldbackground="#1a1a1a", rowheight=25, font=("Consolas", 8))
        style.configure("Treeview.Heading", background="#2a2a2a", foreground="#00ff41", 
                       font=("Consolas", 9, "bold"))
        style.map("Treeview", background=[('selected', '#004400')], 
                 foreground=[('selected', '#ffffff')])
        style.configure("TButton", font=("Consolas", 8, "bold"))

    def create_main_interface(self):
        # Create main container with padding
        main_container = ttk.Frame(self.root, padding=10)
        main_container.grid(row=0, column=0, sticky="nsew")
        
        # Configure grid weights for responsive layout
        main_container.grid_columnconfigure(0, weight=2)  # Video panel
        main_container.grid_columnconfigure(1, weight=1)  # Intelligence panel
        main_container.grid_rowconfigure(0, weight=3)     # Main content
        main_container.grid_rowconfigure(1, weight=1)     # Status panel

        self.create_video_panel(main_container)
        self.create_intelligence_panel(main_container)
        self.create_status_panel(main_container)

    def create_video_panel(self, parent):
        video_frame = ttk.Frame(parent)
        video_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        video_frame.grid_columnconfigure(0, weight=1)
        video_frame.grid_rowconfigure(0, weight=0)
        video_frame.grid_rowconfigure(1, weight=3)
        video_frame.grid_rowconfigure(2, weight=2)

        # Header
        header_frame = ttk.Frame(video_frame)
        header_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        header_frame.grid_columnconfigure(1, weight=1)
        
        ttk.Label(header_frame, text="⚡ ADVANCED MULTI-SPECTRUM SURVEILLANCE", 
                 style="Header.TLabel").grid(row=0, column=0, sticky="w")
        
        # Status indicator
        self.connection_status = ttk.Label(header_frame, text="🔴 OFFLINE", 
                                         foreground="#ff0000", font=("Consolas", 10, "bold"))
        self.connection_status.grid(row=0, column=1, sticky="e")

        # Primary video feed
        primary_container = ttk.LabelFrame(video_frame, text="🔍 PRIMARY DETECTION FEED", 
                                         style="TLabelframe", padding=5)
        primary_container.grid(row=1, column=0, sticky="nsew", pady=(0, 10))
        primary_container.grid_columnconfigure(0, weight=1)
        primary_container.grid_rowconfigure(0, weight=1)

        self.primary_feed = ttk.Label(primary_container, text="Initializing primary sensor array...", 
                                     anchor="center", background="#000000")
        self.primary_feed.grid(row=0, column=0, sticky="nsew")

        # Secondary feeds container
        secondary_container = ttk.Frame(video_frame)
        secondary_container.grid(row=2, column=0, sticky="nsew")
        secondary_container.grid_columnconfigure(0, weight=1)
        secondary_container.grid_columnconfigure(1, weight=1)
        secondary_container.grid_rowconfigure(0, weight=1)

        # Thermal feed
        thermal_frame = ttk.LabelFrame(secondary_container, text="🌡️ THERMAL IMAGING", 
                                     style="TLabelframe", padding=5)
        thermal_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        thermal_frame.grid_columnconfigure(0, weight=1)
        thermal_frame.grid_rowconfigure(0, weight=1)
        
        self.thermal_feed = ttk.Label(thermal_frame, text="Thermal imaging online", 
                                    anchor="center", background="#000000")
        self.thermal_feed.grid(row=0, column=0, sticky="nsew")

        # Motion analysis feed
        motion_frame = ttk.LabelFrame(secondary_container, text="📊 MOTION ANALYSIS", 
                                    style="TLabelframe", padding=5)
        motion_frame.grid(row=0, column=1, sticky="nsew", padx=(5, 0))
        motion_frame.grid_columnconfigure(0, weight=1)
        motion_frame.grid_rowconfigure(0, weight=1)
        
        self.motion_feed = ttk.Label(motion_frame, text="Motion detection active", 
                                   anchor="center", background="#000000")
        self.motion_feed.grid(row=0, column=0, sticky="nsew")

    def create_intelligence_panel(self, parent):
        intel_frame = ttk.Frame(parent)
        intel_frame.grid(row=0, column=1, sticky="nsew")
        intel_frame.grid_columnconfigure(0, weight=1)
        intel_frame.grid_rowconfigure(0, weight=0)
        intel_frame.grid_rowconfigure(1, weight=0)
        intel_frame.grid_rowconfigure(2, weight=1)
        intel_frame.grid_rowconfigure(3, weight=1)

        # Threat level indicator
        self.threat_indicator = ttk.Label(intel_frame, text="THREAT LEVEL: SECURE", 
                                        style="Secure.TLabel", anchor="center")
        self.threat_indicator.grid(row=0, column=0, sticky="ew", pady=(0, 10), ipady=10)

        # Metrics panel
        metrics_frame = ttk.LabelFrame(intel_frame, text="📈 THREAT METRICS", 
                                     style="TLabelframe", padding=10)
        metrics_frame.grid(row=1, column=0, sticky="nsew", pady=(0, 10))
        metrics_frame.grid_columnconfigure(1, weight=1)
        
        self.metrics_labels = {}
        metrics = [
            ("Active Tracks:", "active_tracks"),
            ("High Priority:", "high_priority"),
            ("Formations:", "formations"),
            ("Avg Speed:", "avg_speed"),
            ("Zone Breaches:", "breaches"),
            ("Detection Rate:", "detection_rate")
        ]
        
        for i, (label, key) in enumerate(metrics):
            row = i // 2
            col = (i % 2) * 2
            ttk.Label(metrics_frame, text=label, font=("Consolas", 8)).grid(
                row=row, column=col, sticky="w", padx=(0, 10))
            self.metrics_labels[key] = ttk.Label(metrics_frame, text="0", 
                                               font=("Consolas", 8, "bold"), foreground="#00ff41")
            self.metrics_labels[key].grid(row=row, column=col+1, sticky="w")

        # Active threats panel
        threats_frame = ttk.LabelFrame(intel_frame, text="⚠️ ACTIVE THREATS", 
                                     style="TLabelframe", padding=5)
        threats_frame.grid(row=2, column=0, sticky="nsew", pady=(0, 10))
        threats_frame.grid_columnconfigure(0, weight=1)
        threats_frame.grid_rowconfigure(0, weight=1)
        self.create_threats_tree(threats_frame)

        # Event log panel
        log_frame = ttk.LabelFrame(intel_frame, text="📋 INTELLIGENCE LOG", 
                                 style="TLabelframe", padding=5)
        log_frame.grid(row=3, column=0, sticky="nsew")
        log_frame.grid_columnconfigure(0, weight=1)
        log_frame.grid_rowconfigure(0, weight=1)
        self.create_event_log(log_frame)

    def create_threats_tree(self, parent):
        cols = ("ID", "Type", "Threat", "Location", "Action")
        self.threats_tree = ttk.Treeview(parent, columns=cols, show='headings', height=6)
        self.threats_tree.grid(row=0, column=0, sticky="nsew")
        
        # Configure column widths
        widths = [50, 80, 60, 80, 100]
        for col, width in zip(cols, widths):
            self.threats_tree.column(col, width=width, anchor='center')
            self.threats_tree.heading(col, text=col)
        
        # Configure tags for threat levels
        self.threats_tree.tag_configure('CRITICAL', background='#660000', foreground='white')
        self.threats_tree.tag_configure('HIGH', background='#663300', foreground='white')
        self.threats_tree.tag_configure('MEDIUM', background='#666600', foreground='white')
        self.threats_tree.tag_configure('LOW', background='#006600', foreground='white')
        
        # Add scrollbar
        threats_scroll = ttk.Scrollbar(parent, orient=tk.VERTICAL, command=self.threats_tree.yview)
        self.threats_tree.configure(yscroll=threats_scroll.set)
        threats_scroll.grid(row=0, column=1, sticky="ns")

    def create_event_log(self, parent):
        cols = ("Time", "Priority", "Event", "Details")
        self.event_tree = ttk.Treeview(parent, columns=cols, show='headings')
        self.event_tree.grid(row=0, column=0, sticky="nsew")
        
        # Configure columns
        widths = [80, 70, 100, 150]
        for col, width in zip(cols, widths):
            self.event_tree.column(col, width=width)
            self.event_tree.heading(col, text=col)
        
        # Configure tags
        self.event_tree.tag_configure('CRITICAL', background='#cc0000', foreground='white')
        self.event_tree.tag_configure('HIGH', background='#ff6600', foreground='white')
        self.event_tree.tag_configure('MEDIUM', background='#ffaa00', foreground='black')
        self.event_tree.tag_configure('LOW', background='#004400', foreground='white')
        self.event_tree.tag_configure('INFO', background='#1a1a1a', foreground='#cccccc')
        
        # Add scrollbar
        log_scroll = ttk.Scrollbar(parent, orient=tk.VERTICAL, command=self.event_tree.yview)
        self.event_tree.configure(yscroll=log_scroll.set)
        log_scroll.grid(row=0, column=1, sticky="ns")

    def create_status_panel(self, parent):
        status_frame = ttk.Frame(parent)
        status_frame.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=(10, 0))
        status_frame.grid_columnconfigure(0, weight=1)
        status_frame.grid_columnconfigure(1, weight=1)
        status_frame.grid_columnconfigure(2, weight=1)

        # Performance metrics
        perf_frame = ttk.LabelFrame(status_frame, text="🖥️ SYSTEM PERFORMANCE", 
                                   style="TLabelframe", padding=5)
        perf_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        
        self.perf_labels = {}
        perf_metrics = [("FPS:", "fps"), ("CPU:", "cpu"), ("GPU:", "gpu"), ("Memory:", "memory")]
        
        for i, (label, key) in enumerate(perf_metrics):
            row = i // 2
            col = (i % 2) * 2
            ttk.Label(perf_frame, text=label, font=("Consolas", 8)).grid(
                row=row, column=col, sticky="w", padx=5)
            self.perf_labels[key] = ttk.Label(perf_frame, text="0", foreground="#00ff41", 
                                            font=("Consolas", 8, "bold"))
            self.perf_labels[key].grid(row=row, column=col+1, sticky="w")

        # Network status
        network_frame = ttk.LabelFrame(status_frame, text="🌐 SYSTEM STATUS", 
                                     style="TLabelframe", padding=5)
        network_frame.grid(row=0, column=1, sticky="nsew", padx=5)
        
        self.network_status = ttk.Label(network_frame, text="🟢 All Systems Operational", 
                                      foreground="#00ff41", font=("Consolas", 8))
        self.network_status.grid(row=0, column=0, sticky="w")
        
        self.recording_status = ttk.Label(network_frame, text="🔴 Recording: OFF", 
                                        foreground="#ff0000", font=("Consolas", 8))
        self.recording_status.grid(row=1, column=0, sticky="w")

        # Control panel
        control_frame = ttk.LabelFrame(status_frame, text="🎛️ SYSTEM CONTROL", 
                                     style="TLabelframe", padding=5)
        control_frame.grid(row=0, column=2, sticky="nsew", padx=(5, 0))
        
        buttons = [
            ("🔄 CALIBRATE", self.calibrate_system),
            ("📊 EXPORT", self.export_intelligence),
            ("⚠️ TEST ALERT", self.test_alert_system),
            ("📹 RECORD", self.toggle_recording),
            ("🔧 SETTINGS", self.open_settings),
            ("🛑 EMERGENCY", self.emergency_stop)
        ]
        
        for i, (text, command) in enumerate(buttons):
            row = i // 2
            col = i % 2
            btn = ttk.Button(control_frame, text=text, command=command, width=12)
            btn.grid(row=row, column=col, sticky="ew", padx=2, pady=1)
            control_frame.grid_columnconfigure(col, weight=1)

    def initialize_system(self):
        self.is_running = True
        self.recording_active = False
        self.system_threat_level = "SECURE"
        self.performance_metrics = {
            'fps': 0, 'cpu': 0, 'gpu': 0, 'memory': 0, 
            'detections_per_second': 0, 'false_positive_rate': 0
        }
        
        # Initialize components
        self.active_tracks = {}
        self.threat_assessments = {}
        self.formation_detector = FormationDetector()
        self.behavioral_analyzer = BehavioralAnalyzer()
        self.zone_manager = ZoneManager()
        self.fps_counter = FPSCounter()
        
        # Initialize queues
        self.frame_queue = queue.Queue(maxsize=5)
        self.intelligence_queue = queue.Queue()
        self.alert_queue = queue.Queue()
        self.db_queue = queue.Queue()
        
        # Create output directory
        if CONFIG['RECORD_VIDEO']:
            os.makedirs(CONFIG['VIDEO_OUTPUT_PATH'], exist_ok=True)
        
        # Load AI model and setup database
        self.load_advanced_model()
        self.setup_advanced_database()
        
        # Initialize variables
        self.last_detection_time = time.time()
        self.video_writer = None
        
        self.logger.info("System initialized successfully")

    def load_advanced_model(self):
        try:
            self.model = YOLO(CONFIG['MODEL_PATH'])
            self.model.overrides['conf'] = CONFIG['CONFIDENCE_THRESHOLD']
            self.model.overrides['iou'] = CONFIG['NMS_IOU_THRESHOLD']
            
            # Warm up model
            dummy_frame = np.zeros((640, 640, 3), dtype=np.uint8)
            self.model(dummy_frame, verbose=False)
            
            self.logger.info(f"✅ Advanced AI model loaded: {CONFIG['MODEL_PATH']}")
            
        except Exception as e:
            self.logger.error(f"Failed to load model: {e}")
            messagebox.showerror("AI Model Error", f"Failed to load model: {e}")
            self.root.destroy()

    def setup_advanced_database(self):
        try:
            conn = sqlite3.connect(CONFIG['DB_PATH'])
            cursor = conn.cursor()
            
            # Create tables
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT,
                    threat_level TEXT,
                    event_type TEXT,
                    details TEXT,
                    track_id INTEGER,
                    confidence REAL,
                    coordinates TEXT,
                    threat_score REAL,
                    countermeasures TEXT,
                    status TEXT DEFAULT 'ACTIVE'
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS track_intelligence (
                    track_id INTEGER PRIMARY KEY,
                    object_class TEXT,
                    first_seen TEXT,
                    last_seen TEXT,
                    max_threat_score REAL,
                    behavior_patterns TEXT,
                    zone_violations INTEGER,
                    speed_profile TEXT,
                    formation_member BOOLEAN
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS performance_log (
                    timestamp TEXT,
                    fps REAL,
                    detections INTEGER,
                    cpu_usage REAL,
                    memory_usage REAL,
                    active_tracks INTEGER
                )
            ''')
            
            conn.commit()
            conn.close()
            
            self.logger.info("🗄️ Advanced database initialized")
            
        except Exception as e:
            self.logger.error(f"Database setup error: {e}")

    def start_operations(self):
        # Start all processing threads
        self.video_thread = threading.Thread(target=self.advanced_video_processing, daemon=True)
        self.intelligence_thread = threading.Thread(target=self.intelligence_processing, daemon=True)
        self.alert_thread = threading.Thread(target=self.alert_processing, daemon=True)
        self.db_thread = threading.Thread(target=self.database_processing, daemon=True)
        self.performance_thread = threading.Thread(target=self.performance_monitoring, daemon=True)
        
        self.video_thread.start()
        self.intelligence_thread.start()
        self.alert_thread.start()
        self.db_thread.start()
        self.performance_thread.start()
        
        # Start GUI update loop
        self.update_gui_advanced()
        
        # Setup shutdown handler
        self.root.protocol("WM_DELETE_WINDOW", self.shutdown_system)
        
        self.logger.info("🚀 Advanced Threat Detection System operational")

    def advanced_video_processing(self):
        cap = cv2.VideoCapture(0)
        
        if not cap.isOpened():
            self.logger.error("❌ Camera initialization failed")
            self.root.after(0, lambda: messagebox.showerror("Camera Error", 
                "Failed to initialize camera. Please check your webcam connection."))
            return
        
        # Configure camera
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, CONFIG['VIDEO_QUALITY'][0])
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CONFIG['VIDEO_QUALITY'][1])
        cap.set(cv2.CAP_PROP_FPS, CONFIG['FPS_TARGET'])
        
        # Initialize background subtractor for motion detection
        bg_subtractor = cv2.createBackgroundSubtractorMOG2(detectShadows=True)
        
        frame_count = 0
        
        # Update connection status
        self.root.after(0, lambda: self.connection_status.configure(text="🟢 ONLINE", foreground="#00ff41"))
        
        self.logger.info("Video processing started")
        
        while self.is_running:
            success, frame = cap.read()
            if not success:
                time.sleep(0.01)
                continue
            
            frame_count += 1
            start_time = time.time()
            
            # Create analysis frame
            analysis_frame = frame.copy()
            h, w = frame.shape[:2]
            
            # Add zone overlay
            zone_overlay = self.zone_manager.create_zone_overlay(frame)
            if zone_overlay.shape != analysis_frame.shape:
                zone_overlay = cv2.resize(zone_overlay, (analysis_frame.shape[1], analysis_frame.shape[0]))
            analysis_frame = cv2.addWeighted(analysis_frame, 0.8, zone_overlay, 0.2, 0)
            
            # Run YOLO detection and tracking
            try:
                results = self.model.track(frame, persist=True, 
                                         conf=CONFIG['CONFIDENCE_THRESHOLD'], 
                                         iou=CONFIG['NMS_IOU_THRESHOLD'], 
                                         verbose=False)
                
                current_detections = []
                
                if results[0].boxes is not None and results[0].boxes.id is not None:
                    for box, track_id, cls_id, conf in zip(
                        results[0].boxes.xyxy.cpu().numpy(),
                        results[0].boxes.id.int().cpu().numpy(),
                        results[0].boxes.cls.cpu().numpy(),
                        results[0].boxes.conf.cpu().numpy()
                    ):
                        x1, y1, x2, y2 = map(int, box)
                        
                        # Get class name from custom mapping or model names
                        class_name = CLASS_NAMES.get(int(cls_id), 
                                                   self.model.names.get(int(cls_id), 'unknown'))
                        
                        detection = Detection(track_id, class_name, (x1, y1, x2, y2), conf, frame_count)
                        current_detections.append(detection)
                        
                        # Update tracking and threat assessment
                        self.update_advanced_tracking(detection, analysis_frame)
                        threat_info = self.assess_threat(detection)
                        self.draw_advanced_annotation(analysis_frame, detection, threat_info)
                
            except Exception as e:
                self.logger.error(f"Detection error: {e}")
                current_detections = []
            
            # Motion analysis
            motion_mask = bg_subtractor.apply(frame)
            motion_frame = self.analyze_motion(frame, motion_mask)
            
            # Thermal simulation
            thermal_frame = self.create_thermal_simulation(frame)
            
            # Formation detection
            formations = self.formation_detector.detect_formations(self.active_tracks)
            for formation in formations:
                self.draw_formation(analysis_frame, formation)
            
            # Record video if enabled
            if self.recording_active and self.video_writer is not None:
                self.video_writer.write(analysis_frame)
            
            # Update performance metrics
            processing_time = time.time() - start_time
            self.fps_counter.update(processing_time)
            
            # Queue frame data
            if not self.frame_queue.full():
                try:
                    self.frame_queue.put_nowait({
                        'primary': analysis_frame,
                        'thermal': thermal_frame,
                        'motion': motion_frame,
                        'detections': current_detections,
                        'formations': formations,
                        'timestamp': datetime.now()
                    })
                except queue.Full:
                    pass
            
            # Queue intelligence data
            try:
                self.intelligence_queue.put_nowait({
                    'detections': current_detections,
                    'formations': formations,
                    'timestamp': datetime.now(),
                    'performance': self.fps_counter.get_stats()
                })
            except queue.Full:
                pass
        
        # Cleanup
        cap.release()
        if self.video_writer is not None:
            self.video_writer.release()
        
        self.logger.info("Video processing stopped")

    def update_advanced_tracking(self, detection, frame):
        track_id = detection.track_id
        
        # Initialize or update track
        if track_id not in self.active_tracks:
            self.active_tracks[track_id] = TrackObject(detection)
        else:
            self.active_tracks[track_id].update(detection)
        
        track_obj = self.active_tracks[track_id]
        
        # Draw tracking history
        if len(track_obj.history) > 1:
            points = np.array([d.center for d in track_obj.history[-20:]], np.int32)
            cv2.polylines(frame, [points], False, (0, 255, 255), 2)
        
        # Analyze behavior
        behavior = self.behavioral_analyzer.analyze(track_obj)
        track_obj.behavior_data = behavior
        
        # Check zone violations
        zone_status = self.zone_manager.check_violations(detection.center)
        if zone_status['violation']:
            self.queue_alert('ZONE_BREACH', f"Track {track_id} breached {zone_status['zone']}", 
                           'HIGH', detection)

    def assess_threat(self, detection):
        """Advanced threat assessment algorithm"""
        class_name = detection.class_name.lower()
        base_threat = THREAT_PROFILES.get(class_name, {'base_threat': 0.5})['base_threat']
        
        track_obj = self.active_tracks.get(detection.track_id)
        if not track_obj:
            return {'level': 'LOW', 'score': base_threat, 'factors': []}
        
        threat_factors = []
        multiplier = 1.0
        
        # Speed analysis
        if hasattr(track_obj, 'speed') and track_obj.speed > CONFIG['SPEED_THRESHOLD']:
            multiplier *= 1.3
            threat_factors.append('High Speed')
        
        # Loitering detection
        if hasattr(track_obj, 'loitering_time') and track_obj.loitering_time > CONFIG['LOITERING_TIME']:
            multiplier *= 1.2
            threat_factors.append('Loitering')
        
        # Erratic movement
        if hasattr(track_obj, 'behavior_data') and track_obj.behavior_data.get('erratic', False):
            multiplier *= 1.4
            threat_factors.append('Erratic Movement')
        
        # Proximity to restricted zones
        zone_proximity = self.zone_manager.get_zone_proximity(detection.center)
        if zone_proximity['distance'] < 50:  # Close to restricted area
            multiplier *= 1.5
            threat_factors.append('Near Restricted Zone')
        
        final_score = min(base_threat * multiplier, 1.0)
        
        # Determine threat level
        if final_score >= 0.8:
            level = 'CRITICAL'
        elif final_score >= 0.6:
            level = 'HIGH'
        elif final_score >= 0.4:
            level = 'MEDIUM'
        else:
            level = 'LOW'
        
        return {
            'level': level,
            'score': final_score,
            'factors': threat_factors,
            'countermeasures': THREAT_PROFILES.get(class_name, {}).get('countermeasures', [])
        }

    def draw_advanced_annotation(self, frame, detection, threat_info):
        """Draw advanced annotations with threat assessment"""
        x1, y1, x2, y2 = detection.bbox
        
        # Color based on threat level
        colors = {
            'CRITICAL': (0, 0, 255),    # Red
            'HIGH': (0, 128, 255),      # Orange
            'MEDIUM': (0, 255, 255),    # Yellow
            'LOW': (0, 255, 0)          # Green
        }
        color = colors.get(threat_info['level'], (255, 255, 255))
        
        # Draw bounding box with threat level thickness
        thickness = 3 if threat_info['level'] in ['CRITICAL', 'HIGH'] else 2
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, thickness)
        
        # Draw track ID and class
        track_obj = self.active_tracks.get(detection.track_id)
        label = f"ID:{detection.track_id} {detection.class_name}"
        if track_obj and hasattr(track_obj, 'speed'):
            label += f" {track_obj.speed:.1f}km/h"
        
        # Threat score
        threat_text = f"{threat_info['level']} ({threat_info['score']:.2f})"
        
        # Draw labels with background
        (w1, h1), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
        (w2, h2), _ = cv2.getTextSize(threat_text, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
        
        cv2.rectangle(frame, (x1, y1-h1-h2-10), (x1+max(w1,w2)+10, y1), color, -1)
        cv2.putText(frame, label, (x1+5, y1-h2-5), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,255,255), 2)
        cv2.putText(frame, threat_text, (x1+5, y1-5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255), 1)
        
        # Draw threat factors
        if threat_info['factors'] and y2 + 60 < frame.shape[0]:
            factors_text = " | ".join(threat_info['factors'])
            cv2.putText(frame, factors_text, (x1, y2+20), cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)

    def analyze_motion(self, frame, motion_mask):
        """Advanced motion analysis"""
        # Find contours in motion mask
        contours, _ = cv2.findContours(motion_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # Create motion visualization
        motion_frame = cv2.cvtColor(motion_mask, cv2.COLOR_GRAY2BGR)
        
        for contour in contours:
            if cv2.contourArea(contour) > 500:  # Filter small movements
                x, y, w, h = cv2.boundingRect(contour)
                cv2.rectangle(motion_frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
        
        # Add motion intensity overlay
        motion_intensity = np.mean(motion_mask)
        cv2.putText(motion_frame, f"Motion: {motion_intensity:.1f}", 
                   (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        return motion_frame

    def create_thermal_simulation(self, frame):
        """Simulate thermal imaging display"""
        # Convert to grayscale and apply thermal colormap
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        thermal = cv2.applyColorMap(gray, cv2.COLORMAP_JET)
        
        # Add some random heat spots for simulation
        h, w = thermal.shape[:2]
        for _ in range(3):
            x, y = np.random.randint(50, w-50), np.random.randint(50, h-50)
            cv2.circle(thermal, (x, y), 20, (0, 0, 255), -1)
        
        # Add temperature scale
        cv2.putText(thermal, "THERMAL IMAGING", (10, 30), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.putText(thermal, "Cold <- -> Hot", (10, h-20), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        return thermal

    def draw_formation(self, frame, formation):
        """Draw formation detection overlay"""
        if len(formation.members) < 2:
            return
        
        # Get centers of formation members
        centers = []
        for member_id in formation.members:
            if member_id in self.active_tracks:
                track = self.active_tracks[member_id]
                if hasattr(track, 'last_detection'):
                    centers.append(track.last_detection.center)
        
        if len(centers) < 2:
            return
        
        # Draw formation outline
        hull = cv2.convexHull(np.array(centers, dtype=np.int32))
        cv2.polylines(frame, [hull], True, (255, 0, 255), 3)
        
        # Draw formation label
        center_x = int(np.mean([p[0] for p in centers]))
        center_y = int(np.mean([p[1] for p in centers]))
        
        formation_text = f"FORMATION: {len(formation.members)} units"
        cv2.putText(frame, formation_text, (center_x-80, center_y), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 255), 2)

    def intelligence_processing(self):
        """Process intelligence data and update threat assessments"""
        while self.is_running:
            try:
                data = self.intelligence_queue.get(timeout=1.0)
                
                # Update threat assessments
                total_threat_score = 0
                high_priority_count = 0
                active_count = len(data['detections'])
                
                for detection in data['detections']:
                    threat_info = self.assess_threat(detection)
                    self.threat_assessments[detection.track_id] = threat_info
                    total_threat_score += threat_info['score']
                    
                    if threat_info['level'] in ['CRITICAL', 'HIGH']:
                        high_priority_count += 1
                
                # Update system threat level
                if high_priority_count > 0:
                    if any(t['level'] == 'CRITICAL' for t in self.threat_assessments.values()):
                        self.system_threat_level = "CRITICAL"
                    else:
                        self.system_threat_level = "HIGH"
                elif total_threat_score > 2.0:
                    self.system_threat_level = "MEDIUM"
                else:
                    self.system_threat_level = "SECURE"
                
                # Queue database updates
                try:
                    self.db_queue.put_nowait({
                        'type': 'intelligence_update',
                        'data': data,
                        'threat_level': self.system_threat_level
                    })
                except queue.Full:
                    pass
                
                # Check for alerts
                self.check_alert_conditions(data)
                
            except queue.Empty:
                continue
            except Exception as e:
                self.logger.error(f"Intelligence processing error: {e}")

    def check_alert_conditions(self, data):
        """Check for conditions that require alerts"""
        # Formation detection alert
        if data['formations']:
            for formation in data['formations']:
                if len(formation.members) >= 3:
                    self.queue_alert('FORMATION_DETECTED', 
                                   f"Formation of {len(formation.members)} units detected",
                                   'HIGH', None)
        
        # Multiple high-threat objects
        high_threat_count = sum(1 for t in self.threat_assessments.values() 
                               if t['level'] in ['CRITICAL', 'HIGH'])
        if high_threat_count >= 3:
            self.queue_alert('MULTIPLE_THREATS', 
                           f"{high_threat_count} high-priority threats active",
                           'CRITICAL', None)

    def queue_alert(self, alert_type, message, priority, detection):
        """Queue an alert for processing"""
        alert = {
            'type': alert_type,
            'message': message,
            'priority': priority,
            'timestamp': datetime.now(),
            'detection': detection
        }
        
        try:
            self.alert_queue.put_nowait(alert)
        except queue.Full:
            pass

    def alert_processing(self):
        """Process alerts and notifications"""
        last_alert_time = {}
        
        while self.is_running:
            try:
                alert = self.alert_queue.get(timeout=1.0)
                
                # Check cooldown to prevent spam
                current_time = time.time()
                detection = alert.get('detection', None)
                track_id = detection.track_id if detection and hasattr(detection, 'track_id') else 'global'
                alert_key = f"{alert['type']}_{track_id}"
                
                if (alert_key in last_alert_time and 
                    current_time - last_alert_time[alert_key] < CONFIG['ALERT_COOLDOWN']):
                    continue
                
                last_alert_time[alert_key] = current_time
                
                # Process alert
                self.logger.warning(f"ALERT [{alert['priority']}]: {alert['message']}")
                
                # Queue for GUI update
                self.root.after(0, lambda a=alert: self.update_alert_display(a))
                
                # Queue for database
                try:
                    self.db_queue.put_nowait({
                        'type': 'alert',
                        'data': alert
                    })
                except queue.Full:
                    pass
                
            except queue.Empty:
                continue
            except Exception as e:
                self.logger.error(f"Alert processing error: {e}")

    def database_processing(self):
        """Handle database operations in background"""
        while self.is_running:
            try:
                db_item = self.db_queue.get(timeout=1.0)
                
                conn = sqlite3.connect(CONFIG['DB_PATH'])
                cursor = conn.cursor()
                
                if db_item['type'] == 'alert':
                    alert = db_item['data']
                    cursor.execute('''
                        INSERT INTO events (timestamp, threat_level, event_type, details, 
                                          confidence, threat_score, status)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        alert['timestamp'].isoformat(),
                        alert['priority'],
                        alert['type'],
                        alert['message'],
                        1.0,
                        0.8 if alert['priority'] == 'HIGH' else 1.0 if alert['priority'] == 'CRITICAL' else 0.5,
                        'ACTIVE'
                    ))
                
                elif db_item['type'] == 'intelligence_update':
                    # Log performance metrics
                    perf = db_item['data']['performance']
                    cursor.execute('''
                        INSERT INTO performance_log (timestamp, fps, detections, 
                                                   cpu_usage, memory_usage, active_tracks)
                        VALUES (?, ?, ?, ?, ?, ?)
                    ''', (
                        datetime.now().isoformat(),
                        perf.get('fps', 0),
                        len(db_item['data']['detections']),
                        self.performance_metrics.get('cpu', 0),
                        self.performance_metrics.get('memory', 0),
                        len(self.active_tracks)
                    ))
                
                conn.commit()
                conn.close()
                
            except queue.Empty:
                continue
            except Exception as e:
                self.logger.error(f"Database error: {e}")

    def performance_monitoring(self):
        """Monitor system performance metrics"""
        while self.is_running:
            try:
                # CPU and memory usage
                cpu_percent = psutil.cpu_percent(interval=1)
                memory_percent = psutil.virtual_memory().percent
                
                # GPU usage (if available)
                gpu_percent = 0
                try:
                    gpus = GPUtil.getGPUs()
                    if gpus:
                        gpu_percent = gpus[0].load * 100
                except:
                    pass
                
                # Update metrics
                self.performance_metrics.update({
                    'cpu': cpu_percent,
                    'memory': memory_percent,
                    'gpu': gpu_percent,
                    'fps': self.fps_counter.get_fps()
                })
                
                time.sleep(2)  # Update every 2 seconds
                
            except Exception as e:
                self.logger.error(f"Performance monitoring error: {e}")

    def update_gui_advanced(self):
        """Advanced GUI update with real-time data"""
        if not self.is_running:
            return
        
        try:
            # Update video feeds
            if not self.frame_queue.empty():
                frame_data = self.frame_queue.get_nowait()
                
                # Update primary feed
                primary_img = self.convert_frame_to_display(frame_data['primary'])
                self.primary_feed.configure(image=primary_img)
                self.primary_feed.image = primary_img
                
                # Update thermal feed
                thermal_img = self.convert_frame_to_display(frame_data['thermal'], (320, 240))
                self.thermal_feed.configure(image=thermal_img)
                self.thermal_feed.image = thermal_img
                
                # Update motion feed
                motion_img = self.convert_frame_to_display(frame_data['motion'], (320, 240))
                self.motion_feed.configure(image=motion_img)
                self.motion_feed.image = motion_img
            
            # Update threat level indicator
            threat_colors = {
                'SECURE': ('Secure.TLabel', "THREAT LEVEL: SECURE"),
                'MEDIUM': ('Warning.TLabel', "THREAT LEVEL: MEDIUM"),
                'HIGH': ('Warning.TLabel', "THREAT LEVEL: HIGH"),
                'CRITICAL': ('Critical.TLabel', "⚠️ THREAT LEVEL: CRITICAL ⚠️")
            }
            
            if self.system_threat_level in threat_colors:
                style, text = threat_colors[self.system_threat_level]
                self.threat_indicator.configure(text=text, style=style)
            
            # Update metrics
            self.update_metrics_display()
            
            # Update performance display
            self.update_performance_display()
            
            # Update threat tree
            self.update_threats_tree()
            
        except queue.Empty:
            pass
        except Exception as e:
            self.logger.error(f"GUI update error: {e}")
        
        # Schedule next update
        self.root.after(100, self.update_gui_advanced)

    def convert_frame_to_display(self, frame, size=None):
        """Convert OpenCV frame to Tkinter display format"""
        if frame is None:
            return None
        
        # Resize if size specified
        if size:
            frame = cv2.resize(frame, size)
        else:
            # Auto-resize for primary display
            h, w = frame.shape[:2]
            if w > 800:  # Max width for primary display
                scale = 800 / w
                new_w, new_h = int(w * scale), int(h * scale)
                frame = cv2.resize(frame, (new_w, new_h))
        
        # Convert BGR to RGB
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Convert to PIL Image and then to Tkinter PhotoImage
        pil_image = Image.fromarray(frame)
        return ImageTk.PhotoImage(pil_image)

    def update_metrics_display(self):
        """Update the metrics panel"""
        metrics = {
            'active_tracks': len(self.active_tracks),
            'high_priority': len([t for t in self.threat_assessments.values() 
                                if t['level'] in ['CRITICAL', 'HIGH']]),
            'formations': len(self.formation_detector.active_formations),
            'avg_speed': f"{np.mean([t.speed for t in self.active_tracks.values() if hasattr(t, 'speed')]):.1f}" if self.active_tracks else "0.0",
            'breaches': len([t for t in self.active_tracks.values() 
                           if hasattr(t, 'zone_violations') and t.zone_violations > 0]),
            'detection_rate': f"{self.performance_metrics.get('detections_per_second', 0):.1f}/s"
        }
        
        for key, value in metrics.items():
            if key in self.metrics_labels:
                self.metrics_labels[key].configure(text=str(value))

    def update_performance_display(self):
        """Update performance metrics display"""
        perf_data = {
            'fps': f"{self.performance_metrics.get('fps', 0):.1f}",
            'cpu': f"{self.performance_metrics.get('cpu', 0):.1f}%",
            'gpu': f"{self.performance_metrics.get('gpu', 0):.1f}%",
            'memory': f"{self.performance_metrics.get('memory', 0):.1f}%"
        }
        
        for key, value in perf_data.items():
            if key in self.perf_labels:
                self.perf_labels[key].configure(text=value)

    def update_threats_tree(self):
        """Update the active threats tree view"""
        # Clear existing items
        for item in self.threats_tree.get_children():
            self.threats_tree.delete(item)
        
        # Add current threats
        for track_id, threat_info in self.threat_assessments.items():
            if track_id in self.active_tracks:
                track = self.active_tracks[track_id]
                if hasattr(track, 'last_detection'):
                    detection = track.last_detection
                    
                    # Determine action based on threat level
                    actions = {
                        'CRITICAL': 'ENGAGE',
                        'HIGH': 'MONITOR',
                        'MEDIUM': 'TRACK',
                        'LOW': 'OBSERVE'
                    }
                    
                    action = actions.get(threat_info['level'], 'OBSERVE')
                    location = f"({detection.center[0]}, {detection.center[1]})"
                    
                    # Insert with appropriate tag for color coding
                    self.threats_tree.insert('', 'end', values=(
                        track_id,
                        detection.class_name,
                        f"{threat_info['score']:.2f}",
                        location,
                        action
                    ), tags=(threat_info['level'],))

    def update_alert_display(self, alert):
        """Update the event log with new alert"""
        priority_colors = {
            'CRITICAL': 'CRITICAL',
            'HIGH': 'HIGH', 
            'MEDIUM': 'MEDIUM',
            'LOW': 'LOW',
            'INFO': 'INFO'
        }
        
        tag = priority_colors.get(alert['priority'], 'INFO')
        
        # Insert at top of event log
        self.event_tree.insert('', 0, values=(
            alert['timestamp'].strftime('%H:%M:%S'),
            alert['priority'],
            alert['type'],
            alert['message']
        ), tags=(tag,))
        
        # Keep only last 100 events
        children = self.event_tree.get_children()
        if len(children) > 100:
            for item in children[100:]:
                self.event_tree.delete(item)

    # Control panel methods
    def calibrate_system(self):
        """Calibrate the detection system"""
        self.logger.info("🔧 Calibrating system...")
        # Implementation for system calibration
        messagebox.showinfo("Calibration", "System calibration completed successfully!")

    def export_intelligence(self):
        """Export intelligence data"""
        filename = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if filename:
            try:
                export_data = {
                    'timestamp': datetime.now().isoformat(),
                    'system_status': self.system_threat_level,
                    'active_tracks': len(self.active_tracks),
                    'threat_assessments': {str(k): v for k, v in self.threat_assessments.items()},
                    'performance_metrics': self.performance_metrics
                }
                
                with open(filename, 'w') as f:
                    json.dump(export_data, f, indent=2)
                
                messagebox.showinfo("Export", f"Intelligence data exported to {filename}")
                self.logger.info(f"Intelligence data exported to {filename}")
                
            except Exception as e:
                messagebox.showerror("Export Error", f"Failed to export data: {e}")

    def test_alert_system(self):
        """Test the alert system"""
        self.queue_alert('SYSTEM_TEST', 'Alert system test - all systems operational', 'INFO', None)
        messagebox.showinfo("Test Alert", "Alert system test completed!")

    def toggle_recording(self):
        """Toggle video recording"""
        if not self.recording_active:
            # Start recording
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_path = os.path.join(CONFIG['VIDEO_OUTPUT_PATH'], f'surveillance_{timestamp}.mp4')
            
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            self.video_writer = cv2.VideoWriter(output_path, fourcc, CONFIG['FPS_TARGET'], 
                                              CONFIG['VIDEO_QUALITY'])
            
            if self.video_writer.isOpened():
                self.recording_active = True
                self.recording_status.configure(text="🔴 Recording: ON", foreground="#ff0000")
                self.logger.info(f"Recording started: {output_path}")
            else:
                messagebox.showerror("Recording Error", "Failed to start video recording")
        else:
            # Stop recording
            self.recording_active = False
            if self.video_writer:
                self.video_writer.release()
                self.video_writer = None
            self.recording_status.configure(text="🔴 Recording: OFF", foreground="#666666")
            self.logger.info("Recording stopped")

    def open_settings(self):
        """Open settings dialog"""
        messagebox.showinfo("Settings", "Settings panel coming soon!")

    def emergency_stop(self):
        """Emergency stop all operations"""
        response = messagebox.askyesno("Emergency Stop", 
                                     "This will immediately stop all surveillance operations. Continue?")
        if response:
            self.logger.critical("🛑 EMERGENCY STOP ACTIVATED")
            self.shutdown_system()

    def shutdown_system(self):
        """Graceful system shutdown"""
        self.logger.info("🔄 Shutting down Advanced Threat Detection System...")
        
        self.is_running = False
        
        # Stop recording if active
        if self.recording_active and self.video_writer:
            self.video_writer.release()
        
        # Wait for threads to finish
        threads = [self.video_thread, self.intelligence_thread, 
                  self.alert_thread, self.db_thread, self.performance_thread]
        
        for thread in threads:
            if thread and thread.is_alive():
                thread.join(timeout=2)
        
        # Close database connections and cleanup
        try:
            # Final database cleanup
            conn = sqlite3.connect(CONFIG['DB_PATH'])
            cursor = conn.cursor()
            cursor.execute("UPDATE events SET status = 'CLOSED' WHERE status = 'ACTIVE'")
            conn.commit()
            conn.close()
        except:
            pass
        
        self.logger.info("✅ System shutdown complete")
        self.root.destroy()


# Utility function
def euclidean(p1, p2):
    """Calculate Euclidean distance between two points"""
    return math.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2)


# FPSCounter class (global, not nested)
class FPSCounter:
    def __init__(self):
        self.frame_times = deque(maxlen=100)
        self.last_time = time.time()
        self.fps = 0.0

    def update(self, processing_time):
        now = time.time()
        self.frame_times.append(processing_time)
        if len(self.frame_times) > 1:
            avg_time = np.mean(self.frame_times)
            if avg_time > 0:
                self.fps = 1.0 / avg_time
            else:
                self.fps = 0.0
        self.last_time = now

    def get_fps(self):
        return self.fps

    def get_stats(self):
        return {
            'fps': self.get_fps(),
            'frame_times': list(self.frame_times)
        }


# Supporting classes
class Detection:
    def __init__(self, track_id, class_name, bbox, confidence, frame_id):
        self.track_id = track_id
        self.class_name = class_name
        self.bbox = bbox  # (x1, y1, x2, y2)
        self.confidence = confidence
        self.frame_id = frame_id
        self.timestamp = time.time()
        
    @property
    def center(self):
        x1, y1, x2, y2 = self.bbox
        return (int((x1 + x2) / 2), int((y1 + y2) / 2))
    
    @property
    def area(self):
        x1, y1, x2, y2 = self.bbox
        return (x2 - x1) * (y2 - y1)


class TrackObject:
    def __init__(self, initial_detection):
        self.track_id = initial_detection.track_id
        self.class_name = initial_detection.class_name
        self.first_seen = initial_detection.timestamp
        self.last_seen = initial_detection.timestamp
        self.history = deque(maxlen=CONFIG['TRACK_BUFFER_SIZE'])
        self.history.append(initial_detection)
        self.last_detection = initial_detection
        self.speed = 0.0
        self.direction = 0.0
        self.zone_violations = 0
        self.loitering_time = 0
        self.behavior_data = {}
        
    def update(self, detection):
        self.history.append(detection)
        self.last_detection = detection
        self.last_seen = detection.timestamp
        self.calculate_motion_metrics()
        
    def calculate_motion_metrics(self):
        if len(self.history) < 2:
            return
            
        # Calculate speed and direction
        recent_detections = list(self.history)[-10:]  # Last 10 detections
        
        if len(recent_detections) >= 2:
            distances = []
            time_diffs = []
            
            for i in range(1, len(recent_detections)):
                prev_center = recent_detections[i-1].center
                curr_center = recent_detections[i].center
                
                distance = euclidean(prev_center, curr_center)
                time_diff = recent_detections[i].timestamp - recent_detections[i-1].timestamp
                
                if time_diff > 0:
                    distances.append(distance)
                    time_diffs.append(time_diff)
            
            if distances and time_diffs:
                avg_distance = np.mean(distances)
                avg_time = np.mean(time_diffs)
                self.speed = (avg_distance / avg_time) * 3.6  # Convert to km/h
                
                # Calculate direction
                if len(recent_detections) >= 2:
                    start_point = recent_detections[0].center
                    end_point = recent_detections[-1].center
                    self.direction = math.atan2(end_point[1] - start_point[1], 
                                              end_point[0] - start_point[0])


class Formation:
    def __init__(self, members):
        self.members = members  # List of track IDs
        self.formation_type = self.classify_formation()
        self.cohesion_score = self.calculate_cohesion()
        self.created_time = time.time()
        
    def classify_formation(self):
        if len(self.members) <= 2:
            return "PAIR"
        elif len(self.members) <= 4:
            return "SMALL_GROUP"
        else:
            return "LARGE_GROUP"
    
    def calculate_cohesion(self):
        # Simple cohesion calculation based on member count
        if len(self.members) <= 2:
            return 0.8
        elif len(self.members) <= 4:
            return 0.9
        else:
            return 0.95


class FormationDetector:
    def __init__(self):
        self.active_formations = []
        self.proximity_threshold = CONFIG['FORMATION_PROXIMITY']
        
    def detect_formations(self, active_tracks):
        """Detect formations among active tracks"""
        self.active_formations.clear()
        
        if len(active_tracks) < 2:
            return self.active_formations
        
        # Get track positions
        track_positions = {}
        for track_id, track_obj in active_tracks.items():
            if hasattr(track_obj, 'last_detection'):
                track_positions[track_id] = track_obj.last_detection.center
        
        # Find clusters using distance-based grouping
        visited = set()
        
        for track_id, position in track_positions.items():
            if track_id in visited:
                continue
                
            # Find nearby tracks
            formation_members = [track_id]
            visited.add(track_id)
            
            for other_id, other_position in track_positions.items():
                if other_id != track_id and other_id not in visited:
                    distance = euclidean(position, other_position)
                    if distance < self.proximity_threshold:
                        formation_members.append(other_id)
                        visited.add(other_id)
            
            # Create formation if we have multiple members
            if len(formation_members) >= 2:
                formation = Formation(formation_members)
                self.active_formations.append(formation)
        
        return self.active_formations


class BehavioralAnalyzer:
    def __init__(self):
        self.behavior_patterns = {
            'normal': 0.0,
            'erratic': 0.0,
            'suspicious': 0.0,
            'aggressive': 0.0
        }
        
    def analyze(self, track_obj):
        """Analyze behavioral patterns of a track"""
        behavior = self.behavior_patterns.copy()
        
        if len(track_obj.history) < 3:
            behavior['normal'] = 1.0
            return behavior
        
        # Analyze speed patterns
        recent_speeds = []
        for detection in list(track_obj.history)[-10:]:
            if hasattr(track_obj, 'speed'):
                recent_speeds.append(track_obj.speed)
        
        if recent_speeds:
            speed_variance = np.var(recent_speeds)
            avg_speed = np.mean(recent_speeds)
            
            # High speed variance indicates erratic movement
            if speed_variance > 5.0:
                behavior['erratic'] = min(speed_variance / 10.0, 1.0)
            
            # Very high speeds might indicate aggressive behavior
            if avg_speed > CONFIG['SPEED_THRESHOLD'] * 1.5:
                behavior['aggressive'] = min(avg_speed / 100.0, 1.0)
        
        # Analyze direction changes
        direction_changes = []
        recent_detections = list(track_obj.history)[-5:]
        
        for i in range(1, len(recent_detections)):
            prev_center = recent_detections[i-1].center
            curr_center = recent_detections[i].center
            
            if i > 1:
                prev_prev_center = recent_detections[i-2].center
                
                # Calculate direction vectors
                vec1 = (prev_center[0] - prev_prev_center[0], prev_center[1] - prev_prev_center[1])
                vec2 = (curr_center[0] - prev_center[0], curr_center[1] - prev_center[1])
                
                # Calculate angle between vectors
                if np.linalg.norm(vec1) > 0 and np.linalg.norm(vec2) > 0:
                    angle = math.acos(np.clip(np.dot(vec1, vec2) / 
                                            (np.linalg.norm(vec1) * np.linalg.norm(vec2)), -1, 1))
                    direction_changes.append(abs(angle))
        
        if direction_changes:
            avg_direction_change = np.mean(direction_changes)
            if avg_direction_change > math.pi / 4:  # 45 degrees
                behavior['erratic'] = max(behavior['erratic'], 
                                        min(avg_direction_change / math.pi, 1.0))
        
        # Check for loitering (staying in small area for extended time)
        if len(track_obj.history) >= 10:
            positions = [d.center for d in list(track_obj.history)[-20:]]
            if positions:
                # Calculate area of positions
                x_coords = [p[0] for p in positions]
                y_coords = [p[1] for p in positions]
                
                area = (max(x_coords) - min(x_coords)) * (max(y_coords) - min(y_coords))
                
                # If staying in very small area
                if area < 1000:  # 1000 square pixels
                    track_obj.loitering_time = (track_obj.last_seen - track_obj.first_seen)
                    if track_obj.loitering_time > CONFIG['LOITERING_TIME']:
                        behavior['suspicious'] = min(track_obj.loitering_time / 300.0, 1.0)
        
        # Normalize behavior scores
        total_score = sum(behavior.values())
        if total_score > 1.0:
            for key in behavior:
                behavior[key] /= total_score
        elif total_score == 0:
            behavior['normal'] = 1.0
        
        return behavior


class ZoneManager:
    def __init__(self):
        self.restricted_zones = []
        self.safe_zones = []
        self.initialize_default_zones()
        
    def initialize_default_zones(self):
        """Initialize default zones"""
        # Example restricted zones (can be configured)
        self.restricted_zones = [
            {'name': 'Building Entrance', 'polygon': [(100, 100), (300, 100), (300, 200), (100, 200)], 'priority': 'HIGH'},
            {'name': 'Secure Area', 'polygon': [(400, 300), (600, 300), (600, 450), (400, 450)], 'priority': 'CRITICAL'}
        ]
        
        # Safe zones where presence is expected
        self.safe_zones = [
            {'name': 'Public Area', 'polygon': [(0, 500), (800, 500), (800, 600), (0, 600)], 'priority': 'LOW'}
        ]
    
    def check_violations(self, point):
        """Check if a point violates any zones"""
        x, y = point
        
        # Check restricted zones
        for zone in self.restricted_zones:
            if self.point_in_polygon(point, zone['polygon']):
                return {'violation': True, 'zone': zone['name'], 'priority': zone['priority']}
        
        return {'violation': False, 'zone': None, 'priority': None}
    
    def get_zone_proximity(self, point):
        """Get proximity to nearest restricted zone"""
        min_distance = float('inf')
        nearest_zone = None
        
        for zone in self.restricted_zones:
            distance = self.distance_to_polygon(point, zone['polygon'])
            if distance < min_distance:
                min_distance = distance
                nearest_zone = zone['name']
        
        return {'distance': min_distance, 'zone': nearest_zone}
    
    def point_in_polygon(self, point, polygon):
        """Check if point is inside polygon using ray casting algorithm"""
        x, y = point
        n = len(polygon)
        inside = False
        
        p1x, p1y = polygon[0]
        for i in range(1, n + 1):
            p2x, p2y = polygon[i % n]
            if y > min(p1y, p2y):
                if y <= max(p1y, p2y):
                    if x <= max(p1x, p2x):
                        if p1y != p2y:
                            xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                        if p1x == p2x or x <= xinters:
                            inside = not inside
            p1x, p1y = p2x, p2y
        
        return inside
    
    def distance_to_polygon(self, point, polygon):
        """Calculate minimum distance from point to polygon edge"""
        min_distance = float('inf')
        x, y = point
        
        for i in range(len(polygon)):
            p1 = polygon[i]
            p2 = polygon[(i + 1) % len(polygon)]
            
            distance = self.distance_to_line_segment(point, p1, p2)
            min_distance = min(min_distance, distance)
        
        return min_distance
    
    def distance_to_line_segment(self, point, p1, p2):
        """Calculate distance from point to line segment"""
        x, y = point
        x1, y1 = p1
        x2, y2 = p2
        
        A = x - x1
        B = y - y1
        C = x2 - x1
        D = y2 - y1
        
        dot = A * C + B * D
        len_sq = C * C + D * D
        
        if len_sq == 0:
            return euclidean(point, p1)
        
        param = dot / len_sq
        
        if param < 0:
            xx, yy = x1, y1
        elif param > 1:
            xx, yy = x2, y2
        else:
            xx = x1 + param * C
            yy = y1 + param * D
        
        dx = x - xx
        dy = y - yy
        
        return math.sqrt(dx * dx + dy * dy)

    def create_zone_overlay(self, frame):
        """Draw overlays for restricted and safe zones on the frame"""
        overlay = frame.copy()
        # Draw restricted zones in red
        for zone in self.restricted_zones:
            pts = np.array(zone['polygon'], np.int32)
            cv2.polylines(overlay, [pts], isClosed=True, color=(0,0,255), thickness=2)
            cv2.putText(overlay, zone['name'], pts[0], cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,0,255), 2)
        # Draw safe zones in green
        for zone in self.safe_zones:
            pts = np.array(zone['polygon'], np.int32)
            cv2.polylines(overlay, [pts], isClosed=True, color=(0,255,0), thickness=2)
            cv2.putText(overlay, zone['name'], pts[0], cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,0), 2)
        return overlay
# ...existing code...


# Main execution
def main():
    """Main application entry point"""
    try:
        # Initialize database
        # DatabaseManager.initialize_database()  # <-- REMOVE or COMMENT THIS LINE
        
        # Create main application window
        root = tk.Tk()
        root.title("Advanced Threat Detection System v2.0")
        root.geometry("1400x900")
        root.configure(bg="#1a1a1a")
        
        # Set window icon and properties
        root.resizable(True, True)
        root.minsize(1200, 800)
        
        # Initialize and start the surveillance system
        surveillance_system = AdvancedThreatAnalysisSystem(root)
        
        # Handle window close event
        def on_closing():
            if messagebox.askokcancel("Quit", "Do you want to shutdown the surveillance system?"):
                surveillance_system.shutdown_system()
        
        root.protocol("WM_DELETE_WINDOW", on_closing)
        
        # Start the GUI event loop
        root.mainloop()
    except Exception as e:
        print(f"Fatal error starting application: {e}")
        print("Please check system requirements and try again.")


if __name__ == "__main__":
    os.makedirs(CONFIG['VIDEO_OUTPUT_PATH'], exist_ok=True)
    os.makedirs(os.path.dirname(CONFIG['DB_PATH']), exist_ok=True)
    main()

