import os
import cv2
import numpy as np
import pytesseract
import difflib
from PIL import Image, ImageFilter
from student import Student, Target
from log_utlis import textLog
from utils import drawBoundingBoxes, get_config_property
from video_name_parser import parse_video_names
from timestamp_utils import mkTextTimestamp
import re


# Dictionary of supported HSV color ranges for screen highlights
# The highlight color should be stated in the config.ini file. Note that dark blue will be the default color.
HIGHLIGHT_COLOR_RANGES = {
    "dark blue": {
        "lower": np.array([98, 130, 120]),
        "upper": np.array([110, 200, 180]),
    },
    "yellow": {
        "lower": np.array([20, 100, 100]),
        "upper": np.array([35, 255, 255]),
    },
    "green": {
        "lower": np.array([36, 100, 100]),
        "upper": np.array([85, 255, 255]),
    },
    "light blue": {
        "lower": np.array([86, 100, 100]),
        "upper": np.array([100, 255, 255]),
    },
    "cyan": {
        "lower": np.array([85, 100, 100]),
        "upper": np.array([95, 255, 255]),
    },
    "magenta": {
        "lower": np.array([140, 100, 100]),
        "upper": np.array([170, 255, 255]),
    },
    "orange": {
        "lower": np.array([10, 100, 100]),
        "upper": np.array([25, 255, 255]),
    },
    "gray": {
        "lower": np.array([0, 0, 175]),
        "upper": np.array([180, 15, 205]),
    },
    "red": {
        # Special handling for red wrap-around in HSV space
        "lower1": np.array([0, 100, 100]),
        "upper1": np.array([10, 255, 255]),
        "lower2": np.array([170, 100, 100]),
        "upper2": np.array([180, 255, 255]),
    },

}


def get_color_mask(hsv, color_name):
    """
    Generates an HSV binary mask for the specified highlight color.
    Defaults to 'dark blue' if color_name is unknown or not supported.
    """
    color_key = color_name.lower().strip() if color_name else "dark blue"

    if color_key not in HIGHLIGHT_COLOR_RANGES:
        textLog(f"Warning: Highlight color '{color_name}' not recognized. Falling back to 'dark blue'.")
        color_key = "dark blue"

    color_spec = HIGHLIGHT_COLOR_RANGES[color_key]

    if color_key == "red":
        mask1 = cv2.inRange(hsv, color_spec["lower1"], color_spec["upper1"])
        mask2 = cv2.inRange(hsv, color_spec["lower2"], color_spec["upper2"])
        mask = cv2.bitwise_or(mask1, mask2)
    else:
        mask = cv2.inRange(hsv, color_spec["lower"], color_spec["upper"])

    return mask


def detect_highlights_with_boxes(frame, highlight_color="dark blue"):
    """
    Scans a single frame image for highlighted text using specified color range in HSV space
    and extracts text via Tesseract OCR.
    """
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    mask = get_color_mask(hsv, highlight_color)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    detected_items = []
    for cnt in contours:
        x, y, w, h = cv2.boundingRect(cnt)

        # Filter out tiny noise
        if w > 30 and h > 10:
            cropped_roi = frame[y : y + h, x : x + w]
            gray_crop = cv2.cvtColor(cropped_roi, cv2.COLOR_BGR2GRAY)
            _, thresh_crop = cv2.threshold(
                gray_crop, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
            )
            extracted_text = pytesseract.image_to_string(
                thresh_crop, config="--psm 6"
            ).strip()

            if extracted_text:
                detected_items.append({
                    "text": extracted_text,
                    "bbox": (x, y, w, h)
                })

    return detected_items


def draw_green_bounding_boxes(image_path, highlight_bboxes):
    """
    Draws GREEN bounding boxes around detected highlight regions on an image file.
    """
    img = cv2.imread(image_path)
    if img is None:
        return

    for item in highlight_bboxes:
        x, y, w, h = item["bbox"]
        text = item["text"]

        cv2.rectangle(img, (x, y), (x + w, y + h), (0, 255, 0), 2)
        if text:
            cv2.putText(
                img,
                text,
                (x, max(15, y - 5)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 255, 0),
                1,
            )

    cv2.imwrite(image_path, img)


def format_timestamp(seconds):
    """Formats float/int seconds into mm:ss string format."""
    minutes, secs = divmod(int(seconds), 60)
    return f"{minutes:02d}:{secs:02d}"


def process_videos(source_videos_path, target_output_path, targetSets, userInterval):
    students = []

    # Get target highlight color from config.ini
    try:
        highlight_color = get_config_property('highlight color')
    except Exception:
        highlight_color = "dark blue"

    textLog(f"Configured highlight color: '{highlight_color}'")

    for vidFile in os.listdir(source_videos_path):
        if not vidFile.lower().endswith(('.mp4', '.avi', '.mov', '.mkv', '.wmv')):
            print(f"Ignoring non-video file: {vidFile}")
            continue

        target_text_list = []
        realPath = os.path.join(source_videos_path, vidFile)
        textLog(f"Opening video file '{realPath}'")

        vid = cv2.VideoCapture(realPath)
        if not vid.isOpened():
            textLog(f"Error: Video file '{realPath}' not found")
            continue

        video_total_length = int(vid.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = vid.get(cv2.CAP_PROP_FPS)

        video_length_in_seconds = video_total_length / fps
        video_length_in_seconds_int = int(video_length_in_seconds)

        video_length_expected = int(get_config_property('video length (in minutes)'))
        video_length_expected_in_seconds = video_length_expected * 60
        video_length_ratio = float(video_length_in_seconds_int / video_length_expected_in_seconds)

        parsed_names = parse_video_names(vidFile)
        if not parsed_names:
            textLog(f"Error: No valid names found for '{vidFile}'")
            continue

        student_id, student_name = parsed_names[0]
        vidFile_dir = f"{student_id}_{student_name}"
        student = Student(student_id, student_name, video_total_length)
        student.video_path = os.path.abspath(realPath)

        textLog(f"Video file '{realPath}' opened successfully")

        index = int(fps * 1)
        vid.set(1, index)

        frames_to_process = int(10 * 60 * fps)
        output_dir = os.path.join(target_output_path, vidFile_dir)
        os.makedirs(output_dir, exist_ok=True)

        success, frame = vid.read()
        while success and index < frames_to_process:
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pil_frame = Image.fromarray(frame_rgb)
            sharpened_frame = pil_frame.filter(ImageFilter.SHARPEN)

            timestamp = round(index / fps, 2)
            frame_name = os.path.join(output_dir, f"{vidFile_dir} second-{timestamp}.png")
            sharpened_frame.save(frame_name)

            index += userInterval * fps
            vid.set(1, index)
            success, frame = vid.read()

        vid.release()

        matched_list = []

        # 1. Process extracted frames for rubric keyword matches (RED boxes)
        process_extracted_frames(targetSets, output_dir, target_text_list, student, matched_list)

        # 2. Process extracted frames for text highlights of configured color (GREEN boxes)
        process_frame_highlights(output_dir, student, matched_list, userInterval, highlight_color)

        # 3. Clean up non-matching/redundant frames
        remove_non_matching_frames(output_dir, matched_list)

        # 4. Add Video Length target (Always added last)
        new_target = Target(
            concept="Video length",
            rubrics_group="X",
            target_text="X",
            full_score=0,
            match_result=video_length_ratio,
            timestamp=format_timestamp(video_length_in_seconds_int),
            comments="X"
        )
        student.add_target(new_target)

        students.append(student)

    return students


def process_extracted_frames(targetSets, output_dir, target_text_list, student, matched_list):
    textTimestamps = mkTextTimestamp(targetSets, -1)

    for frame_file in os.listdir(output_dir):
        image_path = os.path.join(output_dir, frame_file)
        imageInstance = Image.open(image_path)
        extractedText = pytesseract.image_to_string(imageInstance, lang='eng')
        textLog(f"Text extracted from '{frame_file}': {extractedText}\n")

        for targetObject in targetSets:
            is_match, default_comment = check_target_match(targetObject, extractedText)

            if is_match > 0:
                textLog(f"Found '{targetObject.target_text}' in '{frame_file}'\n")
                if targetObject.target_text not in target_text_list:
                    target_text_list.append(targetObject.target_text)
                    timestamp = round(float(frame_file.split("second-")[1].split(".")[0]), 2)
                    new_target = Target(
                        concept=targetObject.concept,
                        rubrics_group=targetObject.rubrics_group,
                        target_text=targetObject.target_text,
                        full_score=targetObject.mark,
                        match_result=is_match,
                        timestamp=format_timestamp(timestamp),
                        comments=default_comment
                    )
                    student.add_target(new_target)
                    if frame_file not in matched_list:
                        matched_list.append(frame_file)
                    textTimestamps[targetObject.target_text] = timestamp

                    drawBoundingBoxes(image_path, pytesseract, is_match,
                                      targetObject.full_match_pattern, targetObject.partial_match_pattern,
                                      targetObject.target_text)

# Since that the highlights could appear in many frames, which makes the output spreadsheet extremely long. 
# This function helps to define whether the highlights in two consecutive frame are actually the same.
# The timestamp will be merge into one cell if the highlighted text are considered the same (using SequcenceMatcher) in two consecutive seconds.


def process_frame_highlights(output_dir, student, matched_list, userInterval, highlight_color="dark blue"):
    """
    1. Detects highlights of target highlight_color in frames.
    2. Groups consecutive frames (>=70% similarity).
    3. Deduplicates exact matches across non-consecutive timestamps (combining timestamps with '; ').
    """
    frame_files = sorted(
        [f for f in os.listdir(output_dir) if "second-" in f],
        key=lambda x: float(x.split("second-")[1].split(".")[0]) if "second-" in x else 0
    )

    raw_detections = []
    for frame_file in frame_files:
        image_path = os.path.join(output_dir, frame_file)
        frame_img = cv2.imread(image_path)
        if frame_img is None:
            continue

        detected_items = detect_highlights_with_boxes(frame_img, highlight_color)
        timestamp = float(frame_file.split("second-")[1].split(".")[0])

        for item in detected_items:
            raw_detections.append({
                "timestamp": timestamp,
                "text": item["text"],
                "bbox": item["bbox"],
                "frame_file": frame_file
            })

    if not raw_detections:
        return

    # STEP 1: Group consecutive detections
    consecutive_groups = []
    current_group = [raw_detections[0]]

    for item in raw_detections[1:]:
        prev_t = current_group[-1]["timestamp"]
        prev_text = current_group[-1]["text"]
        curr_t = item["timestamp"]
        curr_text = item["text"]

        time_consecutive = (curr_t - prev_t) <= (userInterval * 1.5)
        similarity = difflib.SequenceMatcher(None, prev_text.lower(), curr_text.lower()).ratio()

        if time_consecutive and similarity >= 0.70:
            current_group.append(item)
        else:
            consecutive_groups.append(current_group)
            current_group = [item]

    if current_group:
        consecutive_groups.append(current_group)

    occurrence_records = []
    for group in consecutive_groups:
        longest_item = max(group, key=lambda x: len(x["text"]))
        best_frame_file = longest_item["frame_file"]
        longest_text = longest_item["text"]

        t_start = group[0]["timestamp"]
        t_end = group[-1]["timestamp"]

        if t_start == t_end:
            time_str = format_timestamp(t_start)
        else:
            time_str = f"{format_timestamp(t_start)} - {format_timestamp(t_end)}"

        occurrence_records.append({
            "text": longest_text,
            "time_str": time_str,
            "best_frame_file": best_frame_file,
            "item": longest_item
        })

    # STEP 2: Non-consecutive exact-match deduplication
    final_highlight_targets = []

    for occ in occurrence_records:
        occ_text = occ["text"]
        matched_target = None

        for target in final_highlight_targets:
            if target["text"].strip().lower() == occ_text.strip().lower():
                matched_target = target
                break

        if matched_target:
            matched_target["timestamps"].append(occ["time_str"])
            matched_target["frames"].append(occ["best_frame_file"])
            matched_target["items"].append(occ["item"])
        else:
            final_highlight_targets.append({
                "text": occ_text,
                "timestamps": [occ["time_str"]],
                "frames": [occ["best_frame_file"]],
                "items": [occ["item"]]
            })

    # STEP 3: Register targets and annotate saved frames
    highlight_counter = 1
    for target_entry in final_highlight_targets:
        combined_time_str = "; ".join(target_entry["timestamps"])

        for frame_file, item in zip(target_entry["frames"], target_entry["items"]):
            if frame_file not in matched_list:
                matched_list.append(frame_file)

            best_image_path = os.path.join(output_dir, frame_file)
            draw_green_bounding_boxes(best_image_path, [item])

# Add the final new target for each highlighted result. Each highlights will create a new target (new row). 
        highlight_target = Target(
            concept=f"Highlight {highlight_counter}",
            rubrics_group="X",
            target_text=target_entry["text"],
            full_score="X",
            match_result="X",
            timestamp=combined_time_str,
            comments="X"
        )
        student.add_target(highlight_target)
        highlight_counter += 1



def check_target_match(targetObject, extractedText):
    is_match = 0
    default_comment = targetObject.comment_no_found

    if targetObject.full_match_pattern:
        full_match_pattern = re.compile(targetObject.full_match_pattern) if targetObject.is_regrex else re.compile(re.escape(targetObject.full_match_pattern))
        if re.search(full_match_pattern, extractedText):
            is_match = 1
            default_comment = targetObject.comment_full_match

    if is_match == 0 and targetObject.partial_match_pattern:
        partial_match_pattern = re.compile(targetObject.partial_match_pattern) if targetObject.is_regrex else re.compile(re.escape(targetObject.partial_match_pattern))
        if re.search(partial_match_pattern, extractedText):
            is_match = 0.5
            default_comment = targetObject.comment_partial_match

    return is_match, default_comment


def remove_non_matching_frames(output_dir, matched_list):
    textLog("Removing extra frames\n")
    for frame_file in os.listdir(output_dir):
        if frame_file not in matched_list:
            os.remove(os.path.join(output_dir, frame_file))
            textLog(f"Deleted '{frame_file}' as there is no matching target text or highlight\n")
