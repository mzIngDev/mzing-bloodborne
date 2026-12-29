// This file is part of the FidelityFX SDK.
//
// Copyright (C) 2024 Advanced Micro Devices, Inc.
// 
// Permission is hereby granted, free of charge, to any person obtaining a copy
// of this software and associated documentation files(the "Software"), to deal
// in the Software without restriction, including without limitation the rights
// to use, copy, modify, merge, publish, distribute, sublicense, and /or sell
// copies of the Software, and to permit persons to whom the Software is
// furnished to do so, subject to the following conditions :
//
// The above copyright notice and this permission notice shall be included in
// all copies or substantial portions of the Software.
//
// THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
// IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
// FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
// AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
// LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
// OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
// THE SOFTWARE.

#ifndef FFX_FRAMEINTERPOLATION_H
#define FFX_FRAMEINTERPOLATION_H

#if BB_FI_HARDWARE_BILINEAR
// The FFX layout's second static sampler (binding 1000 is the point one, despite its name).
layout (set = 0, binding = 1001) uniform sampler bb_s_LinearClamp;
#endif

struct InterpolationSourceColor
{
    FfxFloat32x3 fRaw;
    FfxFloat32x3 fLinear;
    FfxFloat32   fBilinearWeightSum;
};

InterpolationSourceColor NewInterpolationSourceColor()
{
    InterpolationSourceColor c;
    c.fRaw = FfxFloat32x3(0.0, 0.0, 0.0);
    c.fLinear = FfxFloat32x3(0.0, 0.0, 0.0);
    c.fBilinearWeightSum = 0.0;
    return c;
}

InterpolationSourceColor SampleTextureBilinear(FfxBoolean isCurrent, FfxFloat32x2 fUv, FfxFloat32x2 fMotionVector, FfxInt32x2 texSize)
{
    InterpolationSourceColor result = NewInterpolationSourceColor();

    FfxFloat32x2 fReprojectedUv = fUv + fMotionVector;
    BilinearSamplingData bilinearInfo = GetBilinearSamplingData(fReprojectedUv, texSize);

#if BB_FI_HARDWARE_BILINEAR
    // bbport: with all four taps inside the interpolation rectangle the weights sum to 1 and
    // this is a plain bilinear filter, so one filtered sample replaces the four loads.
    if (IsInRect(bilinearInfo.iBasePos, InterpolationRectBase(), InterpolationRectSize() - 1))
    {
        FfxFloat32x3 fFiltered;
        if (isCurrent)
            fFiltered = textureLod(sampler2D(r_current_interpolation_source, bb_s_LinearClamp),
                                   fReprojectedUv * texSize / textureSize(r_current_interpolation_source, 0), 0.0).rgb;
        else
            fFiltered = textureLod(sampler2D(r_previous_interpolation_source, bb_s_LinearClamp),
                                   fReprojectedUv * texSize / textureSize(r_previous_interpolation_source, 0), 0.0).rgb;
#if BB_FI_HARDWARE_BILINEAR == 2 // check build: the difference to the four loads, x16
        FfxFloat32x3 fLoads = FfxFloat32x3(0.0f);
        for (FfxInt32 i = 0; i < 4; i++)
        {
            const FfxInt32x2 iPos = bilinearInfo.iBasePos + bilinearInfo.iOffsets[i];
            fLoads += (isCurrent ? LoadCurrentBackbuffer(iPos) : LoadPreviousBackbuffer(iPos)) * bilinearInfo.fWeights[i];
        }
        fFiltered = abs(fFiltered - fLoads) * 16.0f;
#endif
        result.fRaw               = fFiltered;
        result.fLinear            = RawRGBToLinear(fFiltered);
        result.fBilinearWeightSum = 1.0f;
        return result;
    }
#endif

    FfxFloat32x3 fColor = FfxFloat32x3(0.0, 0.0, 0.0);
    FfxFloat32 fWeightSum = 0.0f;
    for (FfxInt32 iSampleIndex = 0; iSampleIndex < 4; iSampleIndex++) {

        const FfxInt32x2 iOffset = bilinearInfo.iOffsets[iSampleIndex];
        const FfxInt32x2 iSamplePos = bilinearInfo.iBasePos + iOffset;

        if (IsInRect(iSamplePos, InterpolationRectBase(), InterpolationRectSize()))
        {
            FfxFloat32 fWeight = bilinearInfo.fWeights[iSampleIndex];

            if (isCurrent)
                fColor += LoadCurrentBackbuffer(iSamplePos).rgb * fWeight;
            else
                fColor += LoadPreviousBackbuffer(iSamplePos).rgb * fWeight;
            fWeightSum += fWeight;
        }
    }

    //normalize colors
    fColor = (fWeightSum != 0.0f) ? fColor / fWeightSum : FfxFloat32x3(0.0f, 0.0f, 0.0f);

    result.fRaw               = fColor;
    result.fLinear            = RawRGBToLinear(fColor);
    result.fBilinearWeightSum = fWeightSum;

    return result;
}

void updateInPaintingWeight(inout FfxFloat32 fInPaintingWeight, FfxFloat32 fFactor)
{
    fInPaintingWeight = ffxSaturate(ffxMax(fInPaintingWeight, fFactor));
}

#if !BB_FI_NEIGHBOURS
void computeInterpolatedColor(FfxUInt32x2 iPxPos, out FfxFloat32x3 fInterpolatedColor, inout FfxFloat32 fInPaintingWeight)
{
    const FfxFloat32x2 fUvInInterpolationRect = (FfxFloat32x2(iPxPos - InterpolationRectBase()) + 0.5f) / InterpolationRectSize();
    const FfxFloat32x2 fUvInScreenSpace       = (FfxFloat32x2(iPxPos) + 0.5f) / DisplaySize();
    const FfxFloat32x2 fLrUvInInterpolationRect = fUvInInterpolationRect * (FfxFloat32x2(RenderSize()) / GetMaxRenderSize());

    const FfxFloat32x2 fUvLetterBoxScale = FfxFloat32x2(InterpolationRectSize()) / DisplaySize();

    // game MV are top left aligned, the function scales them to render res UV
    VectorFieldEntry gameMv;
    LoadInpaintedGameFieldMv(fUvInInterpolationRect, gameMv);

    // OF is done on the back buffers which already have black bars
    VectorFieldEntry ofMv;
    SampleOpticalFlowMotionVectorField(fUvInScreenSpace, ofMv);

    // Binarize disucclusion factor
    FfxFloat32x2 fDisocclusionFactor = FfxFloat32x2(FFX_EQUAL(ffxSaturate(SampleDisocclusionMask(fLrUvInInterpolationRect).xy), FfxFloat32x2(1.0, 1.0)));

    InterpolationSourceColor fPrevColorGame = SampleTextureBilinear(false, fUvInScreenSpace, +gameMv.fMotionVector * fUvLetterBoxScale, DisplaySize()); // Get in previous frame buffer, the color of interpolated pixel
    InterpolationSourceColor fCurrColorGame = SampleTextureBilinear(true, fUvInScreenSpace, -gameMv.fMotionVector * fUvLetterBoxScale, DisplaySize()); // Get color in current framebuffer, of color of interpolated pixel

    InterpolationSourceColor fPrevColorOF = SampleTextureBilinear(false, fUvInScreenSpace, +ofMv.fMotionVector * fUvLetterBoxScale, DisplaySize());
    InterpolationSourceColor fCurrColorOF = SampleTextureBilinear(true, fUvInScreenSpace, -ofMv.fMotionVector * fUvLetterBoxScale, DisplaySize());

    FfxFloat32 fDisoccludedFactor = 0.0f;

    // Disocclusion logic
    {
        fDisocclusionFactor.x *= FfxFloat32(!gameMv.bPosOutside); // fDisocclusionFactor.x of 1 means the pos of interpolated pixel is within bounds of previous frame.
        fDisocclusionFactor.y *= FfxFloat32(!gameMv.bNegOutside); // fDisocclusionFactor.y of 1 means the pos of interpolated pixel is within bounds of current frame

        // Inpaint in bi-directional disocclusion areas
        updateInPaintingWeight(fInPaintingWeight, FfxFloat32(length(fDisocclusionFactor) <= FFX_FRAMEINTERPOLATION_EPSILON));

        FfxFloat32 t = 0.5f;
        t += 0.5f * (1 - (fDisocclusionFactor.x));
        t -= 0.5f * (1 - (fDisocclusionFactor.y));
        // Say if fDisocclusionFactor.x is 1 and fDisocclusionFactor.y = 0, then t will be 0. fInterpolatedColor will be entirely from fPrevColorGame 
        fInterpolatedColor = ffxLerp(fPrevColorGame.fRaw, fCurrColorGame.fRaw, ffxSaturate(t));
        fDisoccludedFactor = ffxSaturate(1 - ffxMin(fDisocclusionFactor.x, fDisocclusionFactor.y));

        if (fPrevColorGame.fBilinearWeightSum == 0.0f)
        {
            fInterpolatedColor = fCurrColorGame.fRaw;
        }
        else if (fCurrColorGame.fBilinearWeightSum == 0.0f)
        {
            fInterpolatedColor = fPrevColorGame.fRaw;
        }
        if (fPrevColorGame.fBilinearWeightSum == 0 && fCurrColorGame.fBilinearWeightSum == 0)
        {
            fInPaintingWeight = 1.0f;
        }
    }

    {

        FfxFloat32 ofT = 0.5f;

        if (fPrevColorOF.fBilinearWeightSum > 0 && fCurrColorOF.fBilinearWeightSum > 0)
        {
            ofT = 0.5f;
        }
        else if (fPrevColorOF.fBilinearWeightSum > 0)
        {
            ofT = 0;
        } else {
            ofT = 1;
        }

        const FfxFloat32x3 ofColor = ffxLerp(fPrevColorOF.fRaw, fCurrColorOF.fRaw, ofT);

        FfxFloat32 fOF_Sim = NormalizedDot3(fPrevColorOF.fRaw, fCurrColorOF.fRaw);
        FfxFloat32 fGame_Sim = NormalizedDot3(fPrevColorGame.fRaw, fCurrColorGame.fRaw);

        fGame_Sim = ffxLerp(ffxMax(FFX_FRAMEINTERPOLATION_EPSILON, fGame_Sim), 1.0f, ffxSaturate(fDisoccludedFactor));
        FfxFloat32 fGameMvBias = ffxPow(ffxSaturate(fGame_Sim / ffxMax(FFX_FRAMEINTERPOLATION_EPSILON, fOF_Sim)), 1.0f);

        const FfxFloat32 fFrameIndexFactor = FfxFloat32(FrameIndexSinceLastReset() < 10);
        fGameMvBias = ffxLerp(fGameMvBias, 1.0f, fFrameIndexFactor);

        fInterpolatedColor = ffxLerp(ofColor, fInterpolatedColor, ffxSaturate(fGameMvBias));
    }
}

#else
// bbport: a pixel's colour from its own movement and from those around it, each weighed by how well
// the two frames agree along it. The SDK takes one movement a pixel, the game's or the optical
// flow's, by comparing single pixels, and one of the frames wherever the other seems hidden: loose
// pixels and torn edges around whatever moves fast. Without the optical flow, which finds false
// matches in flames and flashes (ffxVkGameMotionOnly leaves its search out). Numbers chosen against
// a game's own frames (tools/mlfg/game_scene.py).
const FfxFloat32 BB_AGREE     = 0.02;  // the mean difference up to which a movement is right as it is
const FfxFloat32 BB_CLOSE     = 0.007; // the difference from which a movement loses weight...
const FfxFloat32 BB_POWER     = 1.35; // ...and how fast: by ratios, so that a good match wins clearly and none does in fire
const FfxFloat32 BB_HIDDEN    = 0.04; // the difference counted for a place seen in one frame only...
const FfxFloat32 BB_HIDDEN_OF = 0.8;  // ...and the part of the measured one (all is new in a flash)
const FfxFloat32 BB_SAME      = 0.25; // movements this close, in pixels, are the same
const FfxFloat32 BB_UNSEEN    = 0.1;  // the difference counted for a place seen in neither, the least trusted
const FfxFloat32 BB_CUBIC     = -0.8; // the bicubic filter's sharpness (-0.5: Catmull-Rom)
const FfxFloat32 BB_DETAIL    = 0.066; // the most detail given back for each ms between the game's frames...
const FfxFloat32 BB_DETAIL_MAX = 2.2;  // ...and in all: 1 doubles it
const FfxInt32 BB_FI_POINTS = 8;

FfxFloat32x3 bbLoad(FfxBoolean isCurrent, FfxFloat32x2 fUv)
{
    return isCurrent ? textureLod(sampler2D(r_current_interpolation_source, bb_s_LinearClamp), fUv, 0.0).rgb
                     : textureLod(sampler2D(r_previous_interpolation_source, bb_s_LinearClamp), fUv, 0.0).rgb;
}

// Bicubic in five filtered samples (the corners left out), kept within what it reads: the
// generated frame as sharp as the real ones, where a bilinear sample would soften it.
FfxFloat32x3 bbSample(FfxBoolean isCurrent, FfxFloat32x2 fUv)
{
    const FfxFloat32x2 fSize = DisplaySize();
    const FfxFloat32x2 fPos = fUv * fSize;
    const FfxFloat32x2 fCentre = floor(fPos - 0.5) + 0.5;
    const FfxFloat32x2 f = fPos - fCentre;
    const FfxFloat32x2 w0 = f * BB_CUBIC * (1.0 + f * (f - 2.0));
    const FfxFloat32x2 w1 = 1.0 + f * f * ((BB_CUBIC + 2.0) * f - (BB_CUBIC + 3.0));
    const FfxFloat32x2 w2 = f * (f * (2.0 * BB_CUBIC + 3.0 - (BB_CUBIC + 2.0) * f) - BB_CUBIC);
    const FfxFloat32x2 w3 = f * f * BB_CUBIC * (1.0 - f);
    const FfxFloat32x2 w12 = w1 + w2;
    const FfxFloat32x2 p0 = (fCentre - 1.0) / fSize, p3 = (fCentre + 2.0) / fSize, p12 = (fCentre + w2 / w12) / fSize;
    const FfxFloat32x3 c = bbLoad(isCurrent, p12);
    const FfxFloat32x3 l = bbLoad(isCurrent, FfxFloat32x2(p0.x, p12.y)), r = bbLoad(isCurrent, FfxFloat32x2(p3.x, p12.y));
    const FfxFloat32x3 t = bbLoad(isCurrent, FfxFloat32x2(p12.x, p0.y)), b = bbLoad(isCurrent, FfxFloat32x2(p12.x, p3.y));
    const FfxFloat32 wc = w12.x * w12.y, wl = w0.x * w12.y, wr = w3.x * w12.y, wt = w12.x * w0.y, wb = w12.x * w3.y;
    const FfxFloat32x3 fSum = (c * wc + l * wl + r * wr + t * wt + b * wb) / (wc + wl + wr + wt + wb);
    return clamp(fSum, min(c, min(min(l, r), min(t, b))), max(c, max(max(l, r), max(t, b))));
}

FfxFloat32x3 bbApart(FfxFloat32x2 fUv, FfxFloat32x2 fMv)
{
    return abs(bbLoad(false, fUv + fMv) - bbLoad(true, fUv - fMv));
}

const FfxFloat32x3 BB_LUMA = FfxFloat32x3(0.3, 0.5, 0.2);

// The first look, enough for most of the frame: the pixel and two others.
FfxBoolean bbAgree(FfxFloat32x2 fUv, FfxFloat32x2 fMv)
{
    const FfxFloat32x2 fStep = FfxFloat32x2(1.5, 0.75) / FfxFloat32x2(DisplaySize());
    return dot(bbApart(fUv, fMv) + bbApart(fUv + fStep, fMv) + bbApart(fUv - fStep, fMv), BB_LUMA) < 3.0 * BB_AGREE;
}

// The game's movement at a place of the generated frame, and in which of the two frames it is seen
// (fi_mask.comp).
void bbMovement(FfxFloat32x2 fUvInRect, out FfxFloat32x2 fMv, out FfxFloat32x2 fSeen)
{
    const FfxFloat32x4 fHere = texelFetch(r_disocclusion_mask, FfxInt32x2(fUvInRect * RenderSize()), 0);
    fSeen = fHere.zw;
    fMv = fHere.xy * (FfxFloat32x2(InterpolationRectSize()) / DisplaySize());
}

// What a place seen in neither frame gets, hidden in one and out of the screen in the other: the
// other's own side of that edge, mirrored and blurred, as a sharp guess would show as an object.
FfxFloat32x3 bbBeyond(FfxBoolean isCurrent, FfxFloat32x2 fThere)
{
    const FfxFloat32x2 fMirrored = 1.0 - abs(1.0 - abs(fThere));
    const FfxFloat32x2 fIn = 0.05 * (FfxFloat32x2(lessThan(fThere, FfxFloat32x2(0.0))) - FfxFloat32x2(greaterThan(fThere, FfxFloat32x2(1.0))));
    return 0.25 * (bbLoad(isCurrent, fMirrored) + bbLoad(isCurrent, fMirrored + fIn)
        + bbLoad(isCurrent, fMirrored + 2.0 * fIn) + bbLoad(isCurrent, fMirrored + 3.0 * fIn));
}

struct BbColour
{
    FfxFloat32x4 fColour; // times its weight, and the weight
    FfxFloat32x4 fDetail; // what it has over the pixels around, and that squared: the same weight
};

// The colour along a movement.
BbColour bbAlong(FfxFloat32x2 fUv, FfxFloat32x2 fMv, FfxFloat32x2 fSeen)
{
    const FfxFloat32x2 BB_RING[4] = FfxFloat32x2[4](FfxFloat32x2(-1.0, -0.4), FfxFloat32x2(0.4, -1.0), FfxFloat32x2(1.0, 0.4), FfxFloat32x2(-0.4, 1.0));
    const FfxFloat32x2 fStep = 3.0 / FfxFloat32x2(DisplaySize());
    FfxFloat32x3 fPrevious = bbLoad(false, fUv + fMv), fCurrent = bbLoad(true, fUv - fMv);
    FfxFloat32x3 fApart = 2.0 * abs(fPrevious - fCurrent), fAroundPrevious = FfxFloat32x3(0.0), fAroundCurrent = FfxFloat32x3(0.0);
    for (FfxInt32 i = 0; i < 4; i++)
    {
        const FfxFloat32x2 fAt = fUv + BB_RING[i] * fStep;
        const FfxFloat32x3 fP = bbLoad(false, fAt + fMv), fC = bbLoad(true, fAt - fMv);
        fApart += abs(fP - fC);
        fAroundPrevious += fP;
        fAroundCurrent += fC;
    }
    const FfxFloat32x3 fDetailPrevious = fPrevious - 0.25 * fAroundPrevious, fDetailCurrent = fCurrent - 0.25 * fAroundCurrent;
    FfxFloat32 fDifference = dot(fApart, BB_LUMA) / 6.0;
    FfxFloat32 t = 0.5;
    if (fSeen.x + fSeen.y == 1.0) // hidden in one frame: the other one alone
    {
        t = fSeen.y;
        fDifference = min(fDifference, BB_HIDDEN + BB_HIDDEN_OF * fDifference);
    }
    else if (fSeen.x + fSeen.y == 0.0)
    {
        const FfxBoolean bInPrevious = IsUvInside(fUv + fMv), bInCurrent = IsUvInside(fUv - fMv);
        if (bInPrevious != bInCurrent)
        {
            fPrevious = fCurrent = bbBeyond(bInPrevious, bInPrevious ? fUv - fMv : fUv + fMv);
            fDifference = BB_UNSEEN;
        }
    }
    const FfxFloat32 fWeight = pow(BB_CLOSE / (BB_CLOSE + fDifference), BB_POWER);
    BbColour along;
    along.fColour = FfxFloat32x4(ffxLerp(fPrevious, fCurrent, t), 1.0) * fWeight;
    along.fDetail = FfxFloat32x4(ffxLerp(fDetailPrevious, fDetailCurrent, t),
        ffxLerp(dot(fDetailPrevious * fDetailPrevious, BB_LUMA), dot(fDetailCurrent * fDetailCurrent, BB_LUMA), t)) * fWeight;
    return along;
}

FfxFloat32x3 bbInterpolate(FfxInt32x2 iPxPos)
{
    const FfxFloat32x2 fUvInRect = (FfxFloat32x2(iPxPos - InterpolationRectBase()) + 0.5f) / InterpolationRectSize();
    const FfxFloat32x2 fUv       = (FfxFloat32x2(iPxPos) + 0.5f) / DisplaySize();
    FfxFloat32x2 fMv, fSeen;
    bbMovement(fUvInRect, fMv, fSeen);
    if (fSeen.x + fSeen.y == 2.0 && bbAgree(fUv, fMv))
        return 0.5 * (bbSample(false, fUv + fMv) + bbSample(true, fUv - fMv));
    const BbColour own = bbAlong(fUv, fMv, fSeen);
    const FfxFloat32x2 fInRect = FfxFloat32x2(DisplaySize()) / FfxFloat32x2(InterpolationRectSize());
    FfxFloat32x4 fSum = 2.0 * own.fColour, fDetail = 2.0 * own.fDetail;
    for (FfxInt32 i = 0; i < BB_FI_POINTS; i++) // three and six render pixels away in turn
    {
        const FfxFloat32 a = 6.2831853 * (FfxFloat32(i) + 0.25) / FfxFloat32(BB_FI_POINTS);
        const FfxFloat32x2 fNear = fUvInRect + FfxFloat32x2(cos(a), sin(a)) * (3.0 + 3.0 * FfxFloat32(i & 1)) / RenderSize();
        if (!IsUvInside(fNear))
            continue;
        FfxFloat32x2 fNearMv, fNearSeen;
        bbMovement(fNear, fNearMv, fNearSeen);
        // Seen where it was read may be out of the screen from here.
        const FfxFloat32x2 fFromMiddle = abs(fUvInRect - 0.5), fToSide = fFromMiddle + abs(fNearMv * fInRect);
        if (max(fToSide.x, fToSide.y) > 0.5)
            fNearSeen *= FfxFloat32x2(IsUvInside(fUvInRect + fNearMv * fInRect), IsUvInside(fUvInRect - fNearMv * fInRect));
        const FfxFloat32x2 fApart = abs(fNearMv - fMv) * DisplaySize();
        const BbColour near = max(fApart.x, fApart.y) < BB_SAME && fNearSeen == fSeen ? own : bbAlong(fUv, fNearMv, fNearSeen);
        fSum += near.fColour;
        fDetail += near.fDetail;
    }
    const FfxFloat32x3 fColour = fSum.rgb / fSum.w;
    // Nothing to give back to what enters or leaves the screen: a single frame shows it.
    if (!IsUvInside(fUvInRect + fMv * fInRect) || !IsUvInside(fUvInRect - fMv * fInRect))
        return fColour;
    // A mean of colours that differ is softer than each of them, grass above all: what is left of the
    // detail is raised to what they had, or every other frame shown would be a softer one.
    fDetail /= fSum.w;
    const FfxFloat32 fLost = sqrt(fDetail.w / max(dot(fDetail.rgb * fDetail.rgb, BB_LUMA), 1e-9)) - 1.0;
    return max(fColour + min(fLost, min(BB_DETAIL * cbFI.deltaTime, BB_DETAIL_MAX)) * fDetail.rgb, FfxFloat32x3(0.0));
}
#endif

void computeFrameinterpolation(FfxInt32x2 iPxPos)
{
    FfxFloat32x3 fColor            = FfxFloat32x3(0, 0, 0);
    FfxFloat32   fInPaintingWeight = 0.0f;

    if (IsInRect(iPxPos, InterpolationRectBase(), InterpolationRectSize()) == false || FrameIndexSinceLastReset() == 0)
    {
        // if we just reset or we are out of the interpolation rect, copy the current back buffer and don't interpolate
        fColor = LoadCurrentBackbuffer(iPxPos);
    }
    else
    {
#if BB_FI_NEIGHBOURS
        fColor = bbInterpolate(iPxPos);
#else
        computeInterpolatedColor(iPxPos, fColor, fInPaintingWeight);
#endif
    }

#if BB_FI_HARDWARE_BILINEAR == 2
    if (bb_field_mismatch)
        fColor = FfxFloat32x3(1.0f, 0.0f, 1.0f);
#endif
#if BB_FI_NEIGHBOURS
    // The HUD, as the SDK's inpainting pass lays it: what differs from the frame without it.
    if (GetHUDLessAttachedFactor() == 1)
    {
        const FfxFloat32x3 fWithout = LoadCurrentBackbuffer(iPxPos).rgb, fWith = LoadPresentBackbuffer(iPxPos).rgb;
        if (fWithout != fWith)
        {
            const FfxFloat32 fHud = CalculateStaticContentFactor(RawRGBToLinear(fWithout), RawRGBToLinear(fWith));
            if (fHud > FFX_FRAMEINTERPOLATION_EPSILON)
            {
                fColor = ffxLerp(fColor, fWith, fHud);
                fInPaintingWeight = 1.0f; // the alpha it leaves there
            }
        }
    }
#endif
    StoreFrameinterpolationOutput(FfxInt32x2(iPxPos), FfxFloat32x4(fColor, fInPaintingWeight));
}

#endif  // FFX_FRAMEINTERPOLATION_H
