from rest_framework import serializers
from .models import StudentProfile, InternshipRequest


class StudentProfileSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source='user.get_full_name', read_only=True)
    email = serializers.EmailField(source='user.email', read_only=True)

    class Meta:
        model = StudentProfile
        fields = ['id', 'student_id', 'full_name', 'email', 'gpa', 'major']
        extra_kwargs = {
            'student_id': {'validators': []},
        }

    def validate_gpa(self, value):
        if value < 2.00:
            raise serializers.ValidationError(
                "GPA must be at least 2.00 to apply for an internship."
            )
        return value


class InternshipRequestSerializer(serializers.ModelSerializer):
    # Challenge A: Writable nested StudentProfile serializer
    student = StudentProfileSerializer()

    class Meta:
        model = InternshipRequest
        fields = [
            'id',
            'student',
            'company_name',
            'position',
            'start_date',
            'end_date',
            'status',
            'created_at',
        ]
        read_only_fields = ['status', 'created_at']

    def validate(self, data):
        start_date = data.get('start_date', getattr(self.instance, 'start_date', None))
        end_date = data.get('end_date', getattr(self.instance, 'end_date', None))

        if start_date and end_date and end_date <= start_date:
            raise serializers.ValidationError({
                "end_date": "End date must be strictly after the start date."
            })
        return data

    def create(self, validated_data):
        student_data = validated_data.pop('student')
        user = self.context['request'].user
        student_id = student_data.get('student_id')

        if StudentProfile.objects.filter(student_id=student_id).exclude(user=user).exists():
            raise serializers.ValidationError({
                "student": {"student_id": ["This student ID already belongs to another user."]}
            })

        # Create or update the authenticated student's profile directly from the nested payload
        student_profile, _ = StudentProfile.objects.update_or_create(
            user=user,
            defaults=student_data,
        )
        return InternshipRequest.objects.create(student=student_profile, **validated_data)

    def update(self, instance, validated_data):
        student_data = validated_data.pop('student', None)

        if student_data:
            student_profile = instance.student
            new_student_id = student_data.get('student_id', student_profile.student_id)

            if (
                StudentProfile.objects.filter(student_id=new_student_id)
                .exclude(pk=student_profile.pk)
                .exists()
            ):
                raise serializers.ValidationError({
                    "student": {"student_id": ["This student ID already belongs to another user."]}
                })

            for attr, value in student_data.items():
                setattr(student_profile, attr, value)
            student_profile.save()

        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance