import os, re, sys, glob, json, math, time, urllib.request, ast, base64, io, lzma, importlib.util
from collections import deque
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np
import pandas as pd
import joblib
import mediapipe as mp
from mediapipe.tasks import python as mpPython
from mediapipe.tasks.python import vision
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import GroupKFold, cross_val_score
from sklearn.metrics import roc_auc_score, roc_curve, balanced_accuracy_score

# Files and folders
faceModel = "face_landmarker.task"
#open source google model for different face shapes
faceModelUrl = ("https://storage.googleapis.com/mediapipe-models/face_landmarker/"
                  "face_landmarker/float16/1/face_landmarker.task")
savedModel = "state_model.joblib"
singleFile = os.path.join("..", "Yughi_TSA_webcam", "attention.py")
daiseeDir = "DAiSEE"
rlddDir = "RLDD"
cewDir = "CEW"
lfwDir = "LFW"
columbiaDir = "ColumbiaGaze"
rtgeneDir = "RT-GENE"
framesDir = "frames"
ownDir = os.path.join(framesDir, "own")
recordPlan = [("screen", 60), ("away", 20), ("screen", 40), ("away", 20),
               ("screen", 40), ("away", 20), ("screen", 30)]

# Settings
videoExts = (".avi", ".mp4", ".mov", ".m4v", ".mkv", ".wmv")
imageExts = (".jpg", ".jpeg", ".png", ".bmp")
sampleFps = 10
step = 1.0
#training goals
scoreWindows = {
    "tired": 60.0,
    "bored": 8.0,
}
scoreNames = list(scoreWindows)
targetAccuracies = {
    "paying_attention": 0.90,
    "tired": 0.95,
    "bored": 0.90,
}
maxUnsureLimits = {
    "paying_attention": 0.10,
    "tired": 0.25,
    "bored": 0.25,
}
attentionSeconds = 8.0
screenSpread = 0.85
minScreenHalf = (10.0, 7.0)
screenHalfWidth = 18.0
screenHalfHeight = 12.0
calibrationSeconds = 120.0
calmClips = 3
infoCols = ("video", "session", "source", "t")
eyeCols = ["eyeBlinkLeft", "eyeBlinkRight", "eyeSquintLeft", "eyeSquintRight",
            "eyeWideLeft", "eyeWideRight", "eyeLookDownLeft", "eyeLookDownRight", "pitch"]
gazeCols = ["eyeLookInLeft", "eyeLookOutLeft", "eyeLookInRight", "eyeLookOutRight",
             "eyeLookUpLeft", "eyeLookUpRight", "eyeLookDownLeft", "eyeLookDownRight",
             "iris_x_left", "iris_x_right", "iris_y_left", "iris_y_right"]
# Parallel workers so it doesn't crash my potato pc
workers = max(1, (os.cpu_count() or 2) - 1)

#labeling training data
def daiseeLabels():
    files = glob.glob(os.path.join(daiseeDir, "**", "*Labels*.csv"), recursive=True)
    if not files:
        return {}
    df = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    df.columns = [c.strip() for c in df.columns]
    df["clip"] = df["ClipID"].astype(str).str.strip().str.rsplit(".", n=1).str[0]
    return df.drop_duplicates("clip").set_index("clip").to_dict("index")

def highLow(value, high, low):
    return 1 if value >= high else 0 if value <= low else None

def targets(source, video, daisee):
    t = dict.fromkeys(scoreNames)
    if source == "rldd":
        t["tired"] = 1 if video.endswith("_10") else 0
    elif source == "daisee" and video in daisee:
        r = daisee[video]
        t["bored"] = highLow(r["Boredom"], 2, 0)
    return t

def calmVideo(source, video, daisee):
    if source == "rldd":
        return video.endswith("_0")
    if source == "daisee" and video in daisee:
        r = daisee[video]
        return r["Engagement"] >= 2 and max(r["Boredom"], r["Confusion"], r["Frustration"]) == 0
    return False

def makeLandmarker(video=True):
    if not os.path.exists(faceModel):
        print("Downloading face landmarker model...", file=sys.stderr)
        urllib.request.urlretrieve(faceModelUrl, faceModel)
    options = vision.FaceLandmarkerOptions(
        base_options=mpPython.BaseOptions(model_asset_path=faceModel),
        running_mode=vision.RunningMode.VIDEO if video else vision.RunningMode.IMAGE,
        num_faces=1, output_face_blendshapes=True, output_facial_transformation_matrixes=True)
    return vision.FaceLandmarker.create_from_options(options)

def analyse(landmarker, frame, t=None):
    h, w = frame.shape[:2]
    if w > 640:
        frame = cv2.resize(frame, (640, int(h * 640 / w)), interpolation=cv2.INTER_AREA)
    image = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
    result = landmarker.detect(image) if t is None else landmarker.detect_for_video(image, int(t * 1000))
    if not result.face_landmarks:
        return None
    # Head angles array
    rot = np.array(result.facial_transformation_matrixes[0])[:3, :3]
    fold = lambda a: a - 180 if a > 90 else a + 180 if a < -90 else a
    pitch = fold(math.degrees(math.atan2(rot[2, 1], rot[2, 2])))
    yaw = fold(math.degrees(math.atan2(-rot[2, 0], math.hypot(rot[0, 0], rot[1, 0]))))
    roll = fold(math.degrees(math.atan2(rot[1, 0], rot[0, 0])))
    feats = {"yaw": yaw, "yaw_abs": abs(yaw), "pitch": pitch, "roll_abs": abs(roll)}
    for c in result.face_blendshapes[0]:
        if c.category_name != "_neutral":
            feats[c.category_name] = c.score
    feats.update(irisPosition(result.face_landmarks[0], w, h))
    return feats

def irisPosition(points, w, h):
    out = {}
    for side, outer, inner, iris in (("left", 263, 362, 473), ("right", 33, 133, 468)):
        a = np.array([points[outer].x * w, points[outer].y * h])
        b = np.array([points[inner].x * w, points[inner].y * h])
        c = np.array([points[iris].x * w, points[iris].y * h])
        along = (a - b) / np.linalg.norm(a - b)
        across = np.array([-along[1], along[0]])
        rel = (c - (a + b) / 2) / np.linalg.norm(a - b)
        out[f"iris_x_{side}"] = float(rel @ along)
        out[f"iris_y_{side}"] = float(rel @ across) * (1 if side == "left" else -1)
    return out

def trainEyeModel():
    """ logistic regression training for eye open vs eye closed """
    cew, lfw = (os.path.join(framesDir, "photos", n + ".csv.gz") for n in ("cew", "lfw"))
    if not (os.path.exists(cew) and os.path.exists(lfw)):
        print("No CEW/LFW frames - using the simple 'eyeBlink > 0.5' rule for closed eyes.")
        return None
    closed, opened = pd.read_csv(cew).dropna(), pd.read_csv(lfw).dropna()
    xMat = pd.concat([closed, opened])[eyeCols].to_numpy()
    y = np.r_[np.ones(len(closed)), np.zeros(len(opened))]
    model = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=2000))
    acc = cross_val_score(model, xMat, y, cv=5, scoring="balanced_accuracy").mean()
    print(f"Eyes-closed helper: {len(closed)} closed (CEW) + {len(opened)} open (LFW) photos, "
          f"balanced accuracy {acc:.1%}")
    return model.fit(xMat, y)

def eyesClosed(df, eyeModel):
    if eyeModel is None:
        return ((df["eyeBlinkLeft"] + df["eyeBlinkRight"]) / 2 > 0.5).to_numpy()
    return eyeModel.predict_proba(df[eyeCols].to_numpy())[:, 1] > 0.5
# more data indexing
def gazePhotos():
    parts = []
    columbia = os.path.join(framesDir, "photos", "columbia_gaze.csv.gz")
    if os.path.exists(columbia):
        d = pd.read_csv(columbia)
        d["person"], d["gaze_h"], d["gaze_v"], d["t"] = "columbia_" + d["person"].astype(str), d["H"], d["V"], np.nan
        parts.append(d)
    for path in sorted(glob.glob(os.path.join(framesDir, "photos", "rtgene", "*.csv.gz"))):
        d = pd.read_csv(path)
        d["person"] = "rtgene_" + d["person"].astype(str)
        d["gaze_h"], d["gaze_v"] = -(d["head_t"] + d["gaze_t"]), d["head_p"] + d["gaze_p"]
        d["t"] = d["frame"] / 30
        parts.append(d)
    if not parts:
        return None
    d = pd.concat(parts, ignore_index=True)
    return d[d["face"].astype(bool)].dropna(subset=gazeCols + ["yaw", "pitch"]).reset_index(drop=True)

class GazeModel:
    def __init__(self, h, v):
        self.h, self.v = h, v

    @staticmethod
    def learn(photos):
        """ linear regression to find looking direction """
        byPerson = photos.groupby("person")
        xMat = (photos[gazeCols] - byPerson[gazeCols].transform("mean")).to_numpy()
        eyeH = photos["gaze_h"] - photos["yaw"]
        eyeV = photos["gaze_v"] + photos["pitch"]
        h = LinearRegression().fit(xMat, eyeH - eyeH.groupby(photos["person"]).transform("mean"))
        v = LinearRegression().fit(xMat, eyeV - eyeV.groupby(photos["person"]).transform("mean"))
        return GazeModel(h, v)

    def direction(self, df):
        xMat = df[gazeCols].to_numpy()
        return df["yaw"].to_numpy() + self.h.predict(xMat), -df["pitch"].to_numpy() + self.v.predict(xMat)

    def directionOne(self, feats):
        x = np.array([[feats[c] for c in gazeCols]])
        return feats["yaw"] + self.h.predict(x)[0], -feats["pitch"] + self.v.predict(x)[0]

def onScreen(h, v, screen):
    return (np.abs(h - screen[0]) <= screen[2]) & (np.abs(v - screen[1]) <= screen[3])

def screenBox(h, v):
    ch, cv = float(np.median(h)), float(np.median(v))
    halfW = max(minScreenHalf[0], float(np.quantile(np.abs(h - ch), screenSpread)))
    halfH = max(minScreenHalf[1], float(np.quantile(np.abs(v - cv), screenSpread)))
    return ch, cv, halfW, halfH

def busiestSpot(h, v):
    size = (screenHalfWidth, screenHalfHeight)
    counts = [onScreen(h, v, (a, b) + size).sum() for a, b in zip(h[::10], v[::10])]
    best = int(np.argmax(counts)) * 10
    return (h[best], v[best]) + size
#testing attention accuracy on unseen before data
def testAttention(photos):
    rng, rows = np.random.default_rng(0), []
    for person in photos.loc[photos["t"].notna(), "person"].unique():
        d = photos[photos["person"] == person].sort_values("t")
        d = d[~np.floor(d["t"] * sampleFps).duplicated()]
        h, v = GazeModel.learn(photos[photos["person"] != person]).direction(d)
        trueH, trueV = d["gaze_h"].to_numpy(), d["gaze_v"].to_numpy()
        trueOn = onScreen(trueH, trueV, busiestSpot(trueH, trueV))
        calibration = trueOn & (rng.random(len(d)) < 0.3)
        guessOn = onScreen(h, v, screenBox(h[calibration], v[calibration]))
        t = d["t"].to_numpy()
        for end in np.arange(t[0] + attentionSeconds, t[-1] + step, step):
            m = (t > end - attentionSeconds) & (t <= end)
            if m.sum() >= 3 * sampleFps:
                rows.append((person, trueOn[m].mean(), guessOn[m].mean(), (trueOn == guessOn)[m].mean()))
    return pd.DataFrame(rows, columns=["person", "true_share", "score", "frames_right"])
#webcam ui 
class Window:
    def __init__(self, length):
        self.length = length
        self.samples, self.start, self.nextSample, self.nextRow = deque(), None, 0.0, 0.0

    def wantsFrame(self, t):
        if t < self.nextSample:
            return False
        self.nextSample = max(self.nextSample + 1 / sampleFps, t)
        return True

    def add(self, t, feats):
        if self.start is None:
            self.start = t
        self.samples.append((t, feats))
        while t - self.samples[0][0] > self.length:
            self.samples.popleft()

    def rowDue(self, t):
        if self.start is None or t - self.start < self.length or t < self.nextRow:
            return False
        self.nextRow = t + step
        return True

    def filledSince(self, t, since):
        return t - max(self.start, since) >= self.length

    def summary(self, eyeModel):
        faces = [f for _, f in self.samples if f is not None]
        faceFrac = len(faces) / max(1, len(self.samples))
        if len(faces) < 10 or faceFrac < 0.5:
            return None
        df = pd.DataFrame(faces)
        seconds = len(self.samples) / sampleFps
        row = {}
        for col in df.columns:
            row[col + "_mean"] = df[col].mean()
            row[col + "_std"] = df[col].std(ddof=0)
        # Blink stats
        closed = eyesClosed(df, eyeModel)
        longest = run = 0
        for c in closed:
            run = run + 1 if c else 0
            longest = max(longest, run)
        row["perclos"] = closed.mean()
        row["blinks_per_min"] = np.sum(closed[1:] & ~closed[:-1]) * 60 / seconds
        row["eyes_closed_longest_s"] = longest / sampleFps
        row["yawn_frac"] = (df["jawOpen"] > 0.6).mean()
        row["brow_down"] = ((df["browDownLeft"] + df["browDownRight"]) / 2).mean()
        row["pitch_range"] = df["pitch"].max() - df["pitch"].min()
        row["head_motion"] = df[["yaw_abs", "pitch", "roll_abs"]].diff().iloc[1:].abs().sum(axis=1).mean()
        row["face_frac"] = faceFrac
        return row
#more data extraction stuff
def findFiles(root, exts):
    return sorted(p for p in glob.glob(os.path.join(root, "**", "*"), recursive=True)
                  if p.lower().endswith(exts))

def daiseeJobs():
    labels = daiseeLabels()
    jobs = []
    for path in findFiles(daiseeDir, videoExts):
        clip = os.path.splitext(os.path.basename(path))[0]
        if "GenderClips" not in path and clip in labels:
            person = os.path.basename(os.path.dirname(os.path.dirname(path)))
            jobs.append(("daisee", clip, path, person))
    print(f"DAiSEE: {len(jobs)} labeled clips.")
    return jobs

def rlddJobs(root):
    jobs = []
    for path in findFiles(root, videoExts):
        stem = os.path.splitext(os.path.basename(path))[0]
        if stem in ("0", "10"):
            person = os.path.basename(os.path.dirname(path))
            fold = re.search(r"Fold(\d+)", path)
            if fold:
                person = f"fold{fold.group(1)}_{person}"
            jobs.append(("rldd", f"{person}_{stem}", path, person))
    print(f"RLDD ({root}): {len(jobs)} labeled videos.")
    return jobs

def videoFrames(path):
    cap, landmarker, sampler = cv2.VideoCapture(path), makeLandmarker(), Window(0)
    fps = cap.get(cv2.CAP_PROP_FPS)
    if not fps or fps != fps or fps > 240:
        fps = 30.0
    rows, i = [], 0
    while cap.grab():
        t = i / fps
        i += 1
        if sampler.wantsFrame(t):
            ok, frame = cap.retrieve()
            if not ok:
                break
            rows.append({"t": t, **(analyse(landmarker, frame, t) or {})})
    cap.release()
    landmarker.close()
    return pd.DataFrame(rows)

def extractOne(job):
    source, vid, path, person = job
    df = videoFrames(path)
    df["session"], df["source"] = person, source
    out = os.path.join(framesDir, source, vid + ".csv.gz")
    df.round(5).to_csv(out + ".tmp", index=False, compression="gzip")
    os.replace(out + ".tmp", out)

def extractPhotos(name, folder):
    out = os.path.join(framesDir, "photos", name + ".csv.gz")
    files = findFiles(folder, imageExts)
    if os.path.exists(out) or not files:
        return
    print(f"{name.upper()}: analysing {len(files)} photos...")
    landmarker, rows = makeLandmarker(video=False), []
    for f in files:
        img = cv2.imread(f)
        feats = analyse(landmarker, img) if img is not None else None
        if feats:
            rows.append(feats)
    landmarker.close()
    os.makedirs(os.path.dirname(out), exist_ok=True)
    pd.DataFrame(rows).to_csv(out, index=False, compression="gzip")
    print(f"  face found in {len(rows)} of {len(files)}")

def gazePhotoJobs(columbiaFolder, rtgeneFolder):
    jobs = []
    for path in findFiles(columbiaFolder, imageExts):
        m = re.search(r"(\d+)_2m_(-?\d+)P_(-?\d+)V_(-?\d+)H", os.path.basename(path))
        if m:
            jobs.append(("columbia_gaze", path, {"person": int(m[1]), "P": int(m[2]), "V": int(m[3]), "H": int(m[4])}))
    for labels in glob.glob(os.path.join(rtgeneFolder, "*", "label_combined.txt")):
        folder = os.path.dirname(labels)
        person = os.path.basename(folder).split("_")[0]
        for line in open(labels):
            n = [float(x) for x in re.findall(r"-?\d+\.?\d*(?:e-?\d+)?", line)]
            img = os.path.join(folder, "inpainted", "face_after_inpainting", f"{int(n[0]):06d}.png")
            if os.path.exists(img):
                jobs.append((f"rtgene/{person}", img, {"person": person, "frame": int(n[0]),
                             **dict(zip(["head_t", "head_p", "gaze_t", "gaze_p"], np.degrees(n[1:5])))}))
    return jobs
#creates the csvs
def gazePhotoRows(jobs):
    landmarker, rows = makeLandmarker(video=False), []
    for name, path, labels in jobs:
        img = cv2.imread(path)
        feats = analyse(landmarker, img) if img is not None else None
        rows.append((name, {**labels, "face": feats is not None, **(feats or {})}))
    landmarker.close()
    return rows

def extractGazePhotos(columbiaFolder=columbiaDir, rtgeneFolder=rtgeneDir):
    jobs = [j for j in gazePhotoJobs(columbiaFolder, rtgeneFolder)
            if not os.path.exists(os.path.join(framesDir, "photos", j[0] + ".csv.gz"))]
    if not jobs:
        return
    print(f"Gaze photos: analysing {len(jobs)}...")
    with ProcessPoolExecutor(workers) as pool:
        rows = [r for part in pool.map(gazePhotoRows, [jobs[i::workers * 4] for i in range(workers * 4)])
                for r in part]
    for name in {n for n, _ in rows}:
        out = os.path.join(framesDir, "photos", name + ".csv.gz")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        pd.DataFrame([r for n, r in rows if n == name]).round(5).to_csv(out, index=False, compression="gzip")

def extract(extraRlddDirs):
    extractPhotos("cew", cewDir)
    extractPhotos("lfw", lfwDir)
    extractGazePhotos()
    jobs = daiseeJobs() + [j for d in [rlddDir] + extraRlddDirs for j in rlddJobs(d)]
    todo = [j for j in jobs if not os.path.exists(os.path.join(framesDir, j[0], j[1] + ".csv.gz"))]
    print(f"{len(jobs) - len(todo)} videos already done, {len(todo)} to go ({workers} at a time).")
    for source in {j[0] for j in todo}:
        os.makedirs(os.path.join(framesDir, source), exist_ok=True)
    t0 = time.time()
    with ProcessPoolExecutor(workers) as pool:
        for k, _ in enumerate(pool.map(extractOne, todo), 1):
            if k % 50 == 0 or k == len(todo):
                eta = (time.time() - t0) / k * (len(todo) - k) / 60
                print(f"[{k}/{len(todo)}] done, about {eta:.0f} min left", flush=True)

def windowRows(args):
    path, eyeModel, length = args
    frames = pd.read_csv(path)
    featCols = [c for c in frames.columns if c not in ("t", "state", "session", "source")]
    window, rows = Window(length), []
    for t, feats in zip(frames["t"], frames[featCols].to_dict("records")):
        window.add(t, None if pd.isna(feats.get("pitch")) else feats)
        if window.rowDue(t):
            rows.append((t, window.summary(eyeModel)))
    if not rows and len(window.samples) >= 3 * sampleFps:
        rows.append((t, window.summary(eyeModel)))
    df = pd.DataFrame([{**r, "t": t} for t, r in rows if r])
    if len(df):
        df["video"] = os.path.basename(path)[:-len(".csv.gz")]
        df["session"], df["source"] = frames["session"].iloc[0], frames["source"].iloc[0]
    return df

def loadRows(files, eyeModel, length):
    with ProcessPoolExecutor(workers) as pool:
        parts = [p for p in pool.map(windowRows, [(f, eyeModel, length) for f in files], chunksize=20)
                 if len(p)]
    df = pd.concat(parts, ignore_index=True)
    cols = [c for c in df.columns if c not in infoCols]
    df[cols] = df[cols].fillna(0)
    return df, cols

def makeModel():
    """ random forrest model architecture """

    return RandomForestClassifier(n_estimators=300, min_samples_leaf=5, n_jobs=-1,
                                  class_weight="balanced_subsample", random_state=0)
#testing metrics
def fairTest(xMat, y, groups, sources):
    p = np.zeros(len(y))
    for trainIdx, testIdx in GroupKFold(n_splits=5).split(xMat, y, groups):
        p[testIdx] = makeModel().fit(xMat[trainIdx], y[trainIdx]).predict_proba(xMat[testIdx])[:, 1]
    fpr, tpr, cuts = roc_curve(y, p)
    cutoff = float(np.clip(cuts[np.argmax(tpr - fpr)], 0.01, 0.99))
    print(f"    AUC {roc_auc_score(y, p):.3f}   balanced accuracy {balanced_accuracy_score(y, p >= cutoff):.1%}"
          f" at cutoff {cutoff:.2f}   (guessing: AUC 0.5, 50%)")
    for s in np.unique(sources):
        m = sources == s
        if len(np.unique(y[m])) == 2 and len(np.unique(sources)) > 1:
            print(f"      {s:7s} AUC {roc_auc_score(y[m], p[m]):.3f}")
    return p, cutoff

def restingRows(df, daisee):
    calm = np.array([calmVideo(s, v, daisee) for s, v in zip(df["source"], df["video"])], dtype=bool)
    calm &= df["t"].to_numpy() <= calibrationSeconds
    rest = np.zeros(len(df), dtype=bool)
    for _, g in df[calm].groupby(["source", "session"]):
        firstVideos = sorted(g["video"].unique())[:calmClips]
        rest[g.index[g["video"].isin(firstVideos)]] = True
    return rest

def minusResting(xMat, people, rest):
    restingFace = pd.DataFrame(xMat[rest]).groupby(people[rest]).mean()
    return xMat - restingFace.reindex(people).to_numpy(dtype=np.float32)

def rescale(p, cutoff):
    return np.where(p < cutoff, 0.5 * p / cutoff, 0.5 + 0.5 * (p - cutoff) / (1 - cutoff))

def answeredAccuracy(y, scores, band, rows):
    ans = rows & (np.abs(scores - 0.5) >= band)
    if ans.sum() < 20 or len(np.unique(y[ans])) < 2:
        return None, 0.0
    return balanced_accuracy_score(y[ans], scores[ans] >= 0.5), ans.sum() / rows.sum()

def pickBand(y, scores, target, maxUnsure, rows):
    bestBand, bestAcc = 0.0, 0.0
    for band in np.arange(0, 0.5, 0.01):
        acc, share = answeredAccuracy(y, scores, band, rows)
        if acc is None or 1 - share > maxUnsure:
            break
        if acc >= target:
            return band
        if acc > bestAcc:
            bestBand, bestAcc = band, acc
    return bestBand
#unsureness metrics
def unsureBand(y, scores, people, target, maxUnsure):
    names = np.unique(people)
    half = np.isin(people, np.random.default_rng(0).permutation(names)[: len(names) // 2])
    checks = []
    for pickOn, checkOn in [(half, ~half), (~half, half)]:
        band = pickBand(y, scores, target, maxUnsure, pickOn)
        acc, share = answeredAccuracy(y, scores, band, checkOn)
        if acc is not None:
            checks.append((acc, share))
    band = pickBand(y, scores, target, maxUnsure, np.ones(len(y), dtype=bool))
    acc, share = np.mean(checks, axis=0) if checks else (float("nan"), 0.0)
    return band, acc, share

def reportBand(score, band, acc, share):
    target, limit = targetAccuracies[score], maxUnsureLimits[score]
    print(f"  yes/no answers with an 'unsure' band of 0.5 +/- {band:.2f}: {acc:.1%} accurate on unseen people,"
          f" 'unsure' {1 - share:.0%} of the time (limit {limit:.0%}) -> accuracy target {target:.0%} "
          f"{'REACHED' if acc >= target else 'NOT reached (best within the unsure limit)'}")
#testing instructions
def framesOnScreen(df, gaze, screen, eyeModel):
    on = np.zeros(len(df), dtype=bool)
    face = df["pitch"].notna().to_numpy()
    if face.any():
        h, v = gaze.direction(df[face])
        on[face] = onScreen(h, v, screen) & ~eyesClosed(df[face], eyeModel)
    return on

def calibratedScreen(df, gaze):
    face = df.dropna(subset=["pitch"])
    return screenBox(*gaze.direction(face))

def testRecordings(gaze, cutoff, band, eyeModel):
    files = sorted(glob.glob(os.path.join(ownDir, "*.csv.gz")))
    if not files:
        print("  (run python attention_training.py record YOURNAME to check it)")
        return
    rows = []
    for f in files:
        d = pd.read_csv(f)
        calibration = d["t"] <= recordPlan[0][1]
        on = framesOnScreen(d, gaze, calibratedScreen(d[calibration], gaze), eyeModel)
        t, truth = d["t"].to_numpy(), d["on_screen"].to_numpy()
        for end in np.arange(recordPlan[0][1] + attentionSeconds, t[-1] + step, step):
            m = (t > end - attentionSeconds) & (t <= end) & ~np.isnan(truth)
            if m.sum() >= 3 * sampleFps:
                rows.append((f, truth[m].mean(), on[m].mean()))
    clear, y = clearWindows(pd.DataFrame(rows, columns=["file", "true_share", "score"]))
    p = rescale(clear["score"].to_numpy(), cutoff)
    answered = np.abs(p - 0.5) >= band
    print(f"  your recordings ({len(files)} files, {len(clear)} clear windows): "
          f"{np.mean((p >= 0.5)[answered] == y[answered]):.1%} right, answering {answered.mean():.0%} of the time")
#DIY training data if needed
def record(name):
    landmarker, cap, sampler, rows = makeLandmarker(), openCamera(), Window(0), []
    ends = np.cumsum([s for _, s in recordPlan])
    start = time.time()
    try:
        while (t := time.time() - start) < ends[-1]:
            ok, frame = cap.read()
            if not ok:
                break
            phase = int(np.searchsorted(ends, t, side="right"))
            what, seconds = recordPlan[phase]
            phaseStart = ends[phase] - seconds
            if sampler.wantsFrame(t):
                label = (1.0 if what == "screen" else 0.0) if t - phaseStart > 2 else np.nan
                rows.append({"t": t, "on_screen": label, **(analyse(landmarker, frame, t) or {})})
            show = cv2.flip(frame, 1)
            text = ("LOOK AT THE SCREEN (read something)" if what == "screen" else
                    "LOOK AWAY: phone, window, desk, around the room")
            cv2.putText(show, f"{text}  {ends[phase] - t:.0f} s", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                        (0, 200, 0) if what == "screen" else (0, 0, 255), 2)
            cv2.imshow("Recording (q = stop)", show)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                return print("Stopped")
    finally:
        cap.release()
        cv2.destroyAllWindows()
        landmarker.close()
    os.makedirs(ownDir, exist_ok=True)
    out = os.path.join(ownDir, f"{name}_{time.strftime('%Y%m%d_%H%M%S')}.csv.gz")
    pd.DataFrame(rows).round(5).to_csv(out, index=False, compression="gzip")
    print(f"Saved {out}. Run 'python attention_training.py train' to see the training analytics.")

def clearWindows(windows):
    clear = windows[(windows["true_share"] >= 0.7) | (windows["true_share"] <= 0.3)]
    return clear, (clear["true_share"] >= 0.7).astype(int).to_numpy()
#training
def trainAttention(eyeModel):
    photos = gazePhotos()
    if photos is None:
        print("No gaze photos")
        return None
    print(f"\n=== paying_attention: gaze model from {len(photos)} photos of {photos['person'].nunique()} people ===")
    windows = testAttention(photos)
    if windows.empty:
        print("  no RT-GENE videos to test on")
        gaze = GazeModel.learn(photos)
        return {"gaze": (gaze.h, gaze.v), "cutoff": 0.5, "band": 0.0}
    clear, y = clearWindows(windows)
    people, scores = clear["person"].to_numpy(), clear["score"].to_numpy()
    fpr, tpr, cuts = roc_curve(y, scores)
    cutoff = float(np.clip(cuts[np.argmax(tpr - fpr)], 0.05, 0.95))
    print(f"  single frames: on/off the screen right {windows['frames_right'].mean():.1%} of the time")
    print(f"  {len(clear)} clear 8 s windows from {len(np.unique(people))} people the model never saw "
          f"({y.mean():.0%} on the screen; {len(windows) - len(clear)} half-and-half windows left out)")
    print(f"    AUC {roc_auc_score(y, scores):.3f}   balanced accuracy "
          f"{balanced_accuracy_score(y, scores >= cutoff):.1%} when over {cutoff:.0%} of frames look on-screen")
    band, acc, share = unsureBand(y, rescale(scores, cutoff), people,
                                   targetAccuracies["paying_attention"], maxUnsureLimits["paying_attention"])
    reportBand("paying_attention", band, acc, share)
    gaze = GazeModel.learn(photos)
    testRecordings(gaze, cutoff, band, eyeModel)
    return {"gaze": (gaze.h, gaze.v), "cutoff": cutoff, "band": band}

def train():
    eyeModel = trainEyeModel()
    attention = trainAttention(eyeModel)
    files = sorted(glob.glob(os.path.join(framesDir, "*", "*.csv.gz")))
    files = [f for f in files if os.path.basename(os.path.dirname(f)) in ("daisee", "rldd")]
    if not files:
        sys.exit("Run extract first.")
    daisee = daiseeLabels()
    rowsByLength, models = {}, {}
    print("AUC ")
    # One model/tree per state
    for score, length in scoreWindows.items():
        if length not in rowsByLength:
            print(f"\nCutting {len(files)} videos into {length:.0f}-second windows...")
            df, cols = loadRows(files, eyeModel, length)
            people = (df["source"] + ":" + df["session"].astype(str)).to_numpy()
            xMat = df[cols].to_numpy(dtype=np.float32)
            rest = restingRows(df, daisee)
            rowsByLength[length] = (df, cols, people, xMat, minusResting(xMat, people, rest), rest)
        df, cols, people, xMat, xRel, rest = rowsByLength[length]
        y = np.array([targets(s, v, daisee)[score] for s, v in zip(df["source"], df["video"])], dtype=float)
        plain = ~np.isnan(y)
        relative = plain & ~rest & ~np.isnan(xRel).any(axis=1)
        if len(np.unique(y[plain])) < 2:
            print(f"\n{score}: no training data - skipped")
            continue
        sources = df["source"].to_numpy()
        print(f"\n=== {score}: {plain.sum()} windows ({np.nanmean(y):.0%} high) from "
              f"{len(np.unique(people[plain]))} people, tested on people the model never saw ===")
        # base model
        print("  plain model (the face as it is):")
        pPlain, cutPlain = fairTest(xMat[plain], y[plain].astype(int), people[plain], sources[plain])
        useRel = False
        # Resting-face model
        if len(np.unique(y[relative])) == 2:
            print(f"  resting-face model (the face minus this person's resting face), "
                  f"{len(np.unique(people[relative]))} people with a resting face:")
            pRel, cutRel = fairTest(xRel[relative], y[relative].astype(int), people[relative], sources[relative])
            pPlainSame = pd.Series(pPlain, index=np.flatnonzero(plain))[np.flatnonzero(relative)].to_numpy()
            aucPlain = roc_auc_score(y[relative], pPlainSame)
            aucRel = roc_auc_score(y[relative], pRel)
            useRel = aucRel > aucPlain + 0.01
            print(f"  same rows: plain AUC {aucPlain:.3f} vs resting-face AUC {aucRel:.3f}"
                  f" -> using the {'resting-face' if useRel else 'plain'} model")
        rows, cutoff, p = (relative, cutRel, pRel) if useRel else (plain, cutPlain, pPlain)
        xUsed = xRel if useRel else xMat
        band, acc, share = unsureBand(y[rows].astype(int), rescale(p, cutoff), people[rows],
                                       targetAccuracies[score], maxUnsureLimits[score])
        reportBand(score, band, acc, share)
        # Final model
        model = makeModel().fit(xUsed[rows], y[rows].astype(int))
        top = pd.Series(model.feature_importances_, index=cols).nlargest(5)
        print("  most useful:", ", ".join(top.index))
        models[score] = (model, cols, cutoff, useRel, band)
    joblib.dump({"models": models, "eye_model": eyeModel, "attention": attention}, savedModel, compress=3)
    print(f"\nSaved {savedModel}. Run 'python attention_training.py export' to put it into {singleFile}.")

def packForest(model):
    #forest of mini-models/"trees"
    feats, vals, sizes = [], [], []
    for est in model.estimators_:
        t = est.tree_
        leaf = t.children_left == -1
        assert np.all(t.children_left[~leaf] == np.flatnonzero(~leaf) + 1)

        thr = t.threshold.astype(np.float32)
        thr = np.where(thr.astype(np.float64) > t.threshold, np.nextafter(thr, np.float32(-np.inf)), thr)
        pYes = t.value[:, 0, 1] / t.value[:, 0].sum(axis=1)
        feats.append(np.where(leaf, -1, t.feature).astype(np.int8))
        vals.append(np.where(leaf, pYes, thr).astype(np.float32))
        sizes.append(t.node_count)
    return np.concatenate(feats), np.concatenate(vals), np.array(sizes, dtype=np.int32)

def asText(data):
    s = base64.b85encode(data).decode()
    return "\n".join(s[i:i + 120] for i in range(0, len(s), 120))

def numberList(values, indent):
    lines, line = [], ""
    for v in [repr(float(x)) for x in values]:
        if line and len(line) + len(v) + indent > 108:
            lines.append(line.rstrip())
            line = ""
        line += v + ", "
    lines.append(line.rstrip(", "))
    return ("\n" + " " * indent).join(lines)
#exports the .joblib model
def export():
    bundle = joblib.load(savedModel)
    models, att, eye = bundle["models"], bundle["attention"], bundle["eye_model"]
    if set(models) != {"tired", "bored"} or att is None or eye is None:
        sys.exit("export needs a model for tired, bored, paying_attention and the eyes-closed helper.")
    arrays = {}
    for name, (model, cols, cutoff, relative, band) in models.items():
        arrays[name + "_feature"], arrays[name + "_value"], arrays[name + "_sizes"] = packForest(model)
        arrays[name + "_cols"] = np.array(cols)
    buf = io.BytesIO()
    np.savez(buf, **arrays)
    scaler, logistic = eye[0], eye[1]
    h, v = att["gaze"]
    stateText = "".join(f'    "{n}": {{"cutoff": {float(c)!r}, "band": {float(b)!r}, "relative": {bool(r)}}},\n'
                        for n, (_, _, c, r, b) in models.items())
    arr = lambda name, x: f"{name} = np.array([{numberList(x, len(name) + 13)}])"
    new = {
        "attentionSettings": f'attentionSettings = {{"cutoff": {float(att["cutoff"])!r}, "band": {float(att["band"])!r}}}',
        "states": "states = {\n" + stateText + "}",
        "eyeMean": arr("eyeMean", scaler.mean_), "eyeScale": arr("eyeScale", scaler.scale_),
        "eyeWeights": arr("eyeWeights", logistic.coef_[0]),
        "eyeIntercept": f"eyeIntercept = {float(logistic.intercept_[0])!r}",
        "gazeHWeights": arr("gazeHWeights", h.coef_), "gazeVWeights": arr("gazeVWeights", v.coef_),
        "forestData": 'forestData = """\n' + asText(lzma.compress(buf.getvalue(), preset=9 | lzma.PRESET_EXTREME)) + '\n"""',
        "faceModelData": 'faceModelData = """\n' + asText(open(faceModel, "rb").read()) + '\n"""',
    }

    # Replace old assignments
    src = open(singleFile, encoding="utf-8").read()
    lines = src.split("\n")
    spots = sorted(((n.lineno, n.end_lineno, n.targets[0].id) for n in ast.parse(src).body
                    if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id in new),
                   reverse=True)
    if {s[2] for s in spots} != set(new):
        sys.exit(f"{singleFile} is missing some of: {', '.join(new)}")
    for start, end, name in spots:
        lines[start - 1:end] = new[name].split("\n")
    open(singleFile, "w", encoding="utf-8", newline="\n").write("\n".join(lines))
    checkExport(models)
#error checking
def checkExport(models):
    spec = importlib.util.spec_from_file_location("exported", singleFile)
    app = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(app)
    forests, rng = app.loadForests(), np.random.default_rng(0)
    for name, (model, cols, *_) in models.items():

        feature = np.concatenate([t.tree_.feature for t in model.estimators_])
        threshold = np.concatenate([t.tree_.threshold for t in model.estimators_])
        used = [threshold[feature == j] for j in range(len(cols))]
        lo = np.array([x.min() if len(x) else 0.0 for x in used])
        hi = np.array([x.max() if len(x) else 1.0 for x in used])
        xMat = (lo + (hi - lo) * rng.random((200, len(cols)))).astype(np.float32)
        diff = np.abs(model.predict_proba(xMat)[:, 1] - np.array([forests[name].predict(x) for x in xMat])).max()
        print(f"  {name}: largest difference from scikit-learn on 200 test rows = {diff:.1e}")
    print(f"Exported the trained models into {singleFile}")

class StateMonitor:
    smooth = 10

    def __init__(self):
        bundle = joblib.load(savedModel)
        self.models, self.eyeModel = bundle["models"], bundle["eye_model"]
        self.attention = bundle.get("attention")
        self.gaze = GazeModel(*self.attention["gaze"]) if self.attention else None
        self.landmarker = makeLandmarker()
        self.windows = {winLen: Window(winLen) for winLen in set(scoreWindows.values())}
        self.short = self.windows[min(self.windows)]
        self.recent = {s: deque(maxlen=self.smooth) for s in scoreNames}
        self.onScreen = deque()
        self.start = time.time()
        self.latest = {"face": False, "calibrating": True, "scores": {}}
        self.calibrate()
#calibration for individual people
    def calibrate(self):
        self.calibrationStart = time.time() - self.start
        self.resting = {winLen: [] for winLen in self.windows}
        self.restingFace = {}
        self.calibrationFrames, self.screen = [], None
        self.onScreen.clear()

    def process(self, frame):
        t = time.time() - self.start
        if not self.short.wantsFrame(t):
            return None
        feats = analyse(self.landmarker, frame, t)
        for w in self.windows.values():
            w.add(t, feats)
        calibrating = t - self.calibrationStart <= calibrationSeconds
        self.trackGaze(t, feats, calibrating)
        if not self.short.rowDue(t):
            return None
        rows = {winLen: w.summary(self.eyeModel) for winLen, w in self.windows.items() if t - w.start >= winLen}

        # Save resting face
        if calibrating:
            for winLen, row in rows.items():
                if row and self.windows[winLen].filledSince(t, self.calibrationStart):
                    self.resting[winLen].append(row)
        elif not self.restingFace:
            self.restingFace = {winLen: pd.DataFrame(r).mean() for winLen, r in self.resting.items() if r}

        # Score tired and bored 
        for score, (model, cols, cutoff, relative, band) in self.models.items():
            winLen = scoreWindows[score]
            row = rows.get(winLen)
            if row is None:
                continue
            x = np.array([[row.get(c, 0.0) for c in cols]], dtype=np.float32)
            if relative:
                if winLen not in self.restingFace:
                    continue
                x = x - self.restingFace[winLen].reindex(cols).fillna(0).to_numpy(dtype=np.float32)
            self.recent[score].append(float(rescale(model.predict_proba(x)[0, 1], cutoff)))
        scores = {s: round(float(np.mean(q)), 2) if q else None for s, q in self.recent.items()}

        answers = {s: self.answer(scores[s], m[4]) for s, m in self.models.items()}
        scores["paying_attention"], answers["paying_attention"] = self.attentionScore(t)
        out = {"paying_attention": answers["paying_attention"], "tired": answers.get("tired"),
               "bored": answers.get("bored"), "face": feats is not None, "calibrating": calibrating,
               "scores": scores, "time": time.time()}
        self.latest = out
        return out

    def trackGaze(self, t, feats, calibrating):
        if self.attention is None:
            return
        if calibrating and feats is not None:
            self.calibrationFrames.append(feats)
            n = len(self.calibrationFrames)
            if n >= 5 * sampleFps and n % sampleFps == 0:
                self.screen = calibratedScreen(pd.DataFrame(self.calibrationFrames), self.gaze)
        if self.screen is None:
            return
        df = pd.DataFrame([feats if feats is not None else {"pitch": np.nan}])
        self.onScreen.append((t, bool(framesOnScreen(df, self.gaze, self.screen, self.eyeModel)[0])))
        while t - self.onScreen[0][0] > attentionSeconds:
            self.onScreen.popleft()

    def attentionScore(self, t):
        if self.attention is None or not self.onScreen or t - self.onScreen[0][0] < attentionSeconds - 1:
            return None, None
        score = float(rescale(np.mean([on for _, on in self.onScreen]), self.attention["cutoff"]))
        return round(score, 2), self.answer(score, self.attention["band"])

    @staticmethod
    def answer(score, band):
        if score is None:
            return None
        if abs(score - 0.5) < band:
            return "unsure"
        return "yes" if score >= 0.5 else "no"
# webcam 
def openCamera():
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW) if os.name == "nt" else cv2.VideoCapture(0)
    if not cap.isOpened():
        raise RuntimeError("Could not open camera")
    return cap

def live(jsonMode):
    if not os.path.exists(savedModel):
        sys.exit("No model yet. Run 'train' first.")
    mon, cap, winName = StateMonitor(), openCamera(), "Face states (q = quit, c = recalibrate)"
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            out = mon.process(frame)
            if out and jsonMode:
                print(json.dumps(out), flush=True)
            show = cv2.flip(frame, 1)
            s = mon.latest
            # Draws state labels
            for i, name in enumerate(["paying_attention", "tired", "bored"]):
                a = s.get(name)
                color = {"yes": (0, 200, 0), "no": (0, 0, 255)}.get(a, (200, 200, 200))
                if name != "paying_attention":
                    color = {"yes": (0, 0, 255), "no": (0, 200, 0)}.get(a, (200, 200, 200))
                cv2.putText(show, f"{name.replace('_', ' ')}: {a or '-'}", (10, 30 + 26 * i),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2)
            if mon.latest["calibrating"]:
                left = calibrationSeconds - (time.time() - mon.start - mon.calibrationStart)
                cv2.putText(show, f"Calibrating: relax and use your screen normally ({max(0, left):.0f} s)",
                            (10, show.shape[0] - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
            cv2.imshow(winName, show)
            #controls
            key = cv2.waitKey(1) & 0xFF
            if key == ord("c"):
                mon.calibrate()
            if key == ord("q") or cv2.getWindowProperty(winName, cv2.WND_PROP_VISIBLE) < 1:
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()

# Cmd prmpt modes
if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "extract":
      #converts data to csv
        extract([os.path.abspath(a) for a in sys.argv[2:]])
    elif mode == "train":
      #trains models
        train()
    elif mode == "export":
      #exports the model
        export()
    elif mode == "live":
      #runs the model on webcam
        live("--json" in sys.argv)
    elif mode == "record":
      #DIY data
        record(sys.argv[2] if len(sys.argv) > 2 else "me")
    else:
        print(__doc__)


#REQUIRED DATASET CITATIONS
#DO NOT REMOVE
#DAiSEE
#Its terms of use require citing BOTH of these:
#A. Gupta, A. D'Cunha, K. Awasthi, and V. Balasubramanian,
#"DAiSEE: Towards User Engagement Recognition in the Wild,"
#arXiv preprint arXiv:1609.01885, 2016.
#https://arxiv.org/abs/1609.01885
#A. Kamath, A. Biswas, and V. Balasubramanian,
#"A Crowdsourced Approach to Student Engagement Recognition in
#e-Learning Environments,"
#in Proc. IEEE Winter Conference on Applications of Computer Vision
#(WACV), 2016.
#Dataset page: https://people.iith.ac.in/vineethnb/resources/daisee/index.html
#UTA-RLDD
#R. Ghoddoosian, M. Galib, and V. Athitsos,
#"A Realistic Dataset and Baseline Temporal Model for Early Drowsiness
#Detection,"
#in Proc. IEEE/CVF Conference on Computer Vision and Pattern Recognition
#Workshops (CVPRW), 2019.
#https://arxiv.org/abs/1904.07312
#Dataset page: https://sites.google.com/view/utarldd/home
#CEW
#F. Song, X. Tan, X. Liu, and S. Chen,
#"Eyes Closeness Detection from Still Images with Multi-scale Histograms
#of Principal Oriented Gradients,"
#Pattern Recognition, vol. 47, no. 9, pp. 2825-2838, 2014.
#LFW
#G. B. Huang, M. Ramesh, T. Berg, and E. Learned-Miller,
#"Labeled Faces in the Wild: A Database for Studying Face Recognition
#in Unconstrained Environments,"
#University of Massachusetts, Amherst, Technical Report 07-49, 2007.
#scikit-learn's fetch_lfw_people downloads the "funneled" (aligned)
#version of LFW, which the LFW authors ask to also be cited as:
#G. B. Huang, V. Jain, and E. Learned-Miller,
#"Unsupervised Joint Alignment of Complex Images,"
#in Proc. IEEE International Conference on Computer Vision (ICCV), 2007.
#Dataset page: https://vis-www.cs.umass.edu/lfw/
#Columbia Gaze Data Set
#B. A. Smith, Q. Yin, S. K. Feiner, and S. K. Nayar,
#"Gaze Locking: Passive Eye Contact Detection for Human-Object Interaction,"
#in Proc. ACM Symposium on User Interface Software and Technology (UIST),
#pp. 271-280, 2013.
#Dataset page: https://www.cs.columbia.edu/CAVE/databases/columbia_gaze/
#RT-GENE
#T. Fischer, H. J. Chang, and Y. Demiris,
#"RT-GENE: Real-Time Eye Gaze Estimation in Natural Environments,"
#in Proc. European Conference on Computer Vision (ECCV), pp. 334-352, 2018.
#Dataset page: https://zenodo.org/records/2529036
