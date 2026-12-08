# 第21课 分类、关键点、绑定与分割：扩展模型家族

本节成品：为每种输出建立独立的后处理与验证表。

前置与起点：第8、18课。

## 先理解这一层

检测输出框；分类输出类别分数；关键点输出位置及置信度；分割输出像素/实例mask；binding输出对象间关系。虽然都会经过模型执行，它们的后处理和回填对象不同。人脸PF、姿态裁剪、属性分类也有各自坐标和父子身份。

先选择一个真实param.json，看model_type再找Filler，而不是从文件名猜任务。分类中多个类是softmax互斥还是sigmoid独立，需模型契约；关键点是否归一化、热力图怎样解码、低置信关键点是否允许裁剪，都要逐项证明。

## 一步一步做

除特别注明，命令均在书根目录执行。练习文件放在`/tmp/my-algorithm-course`；长期笔记请另存到自己的目录。

打开pplcore-std的models/binding.rs、classifier_with_reg.rs、keypointer.rs与keypoints/、segmentation/，每次只追一个实际启用的实现。为它制作六列：输入、输出tensor、shape/dtype、映射公式、回填身份、边界案例。

具体带做案例选当前building的skeleton→皮肤属性链：先在图中找到skeleton输入与批次，再查CropSkeletonPartByKps、CropSkeletonAttrInference、skin属性排除条件，确认不是把整张原图当属性模型输入。查看点阈值、padding颜色与crop尺寸，然后比较对应模型param.json。

动手在自己的小实验中定义两个crop（左红、右黑），分别送入教学推理，再将结果回填各自item_id；交换执行顺序，结果仍要归属正确父对象。保留crop→item_id映射字典，不用结果数组下标代表目标身份。

## 故意做错一次

人物A的属性出现在人物B上，输出分数本身可能完全正常；这是关联错误。

## 修复与验收

检查crop/父item/batch sample三份身份，再查坐标。真实分类、关键点和分割必须单独做正反素材，不以检测实验代验。

## 对照真实源码与继续阅读

- [深入阅读第23章](../chapters/part4/23-attribute-classification-keypoints.md)
- [深入阅读第26章](../chapters/part4/26-model-replacement-validation.md)
- [深入阅读第44章](../chapters/part7/44-pplcore-std-rs-deep.md)
- [深入阅读第75章](../chapters/part11/75-pplcore-std-maintainer.md)
