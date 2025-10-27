/**
 * Review Management System
 * Handles all review-related functionality including CRUD operations
 */

class ReviewManager {
    constructor(productId, userId) {
        this.productId = productId;
        this.userId = userId;
        this.currentPage = 1;
        this.currentRating = 0;
        this.editRating = 0;
        
        this.init();
    }

    init() {
        this.bindEvents();
        this.loadReviews(1);
    }

    bindEvents() {
        // Use event delegation for star rating
        document.addEventListener('click', (e) => {
            if (e.target.closest('.star-wrapper')) {
                const wrapper = e.target.closest('.star-wrapper');
                const rating = parseInt(wrapper.dataset.rating);
                console.log('Star clicked via delegation:', rating);
                this.handleStarClickDirect(rating);
            }
        });

        document.addEventListener('mouseenter', (e) => {
            if (e.target.closest('.star-wrapper')) {
                const wrapper = e.target.closest('.star-wrapper');
                const rating = parseInt(wrapper.dataset.rating);
                this.handleStarHoverDirect(rating);
            }
        }, true);

        document.addEventListener('mouseleave', (e) => {
            if (e.target.closest('.stars')) {
                this.handleStarsLeave();
            }
        });

        // Filter buttons
        document.querySelectorAll('.filter-btn').forEach(btn => {
            btn.addEventListener('click', (e) => this.handleFilterClick(e));
        });

        // Form submission
        const reviewForm = document.getElementById('reviewForm');
        if (reviewForm) {
            reviewForm.addEventListener('submit', (e) => this.handleSubmitReview(e));
        }

        // Cancel button
        const cancelBtn = document.getElementById('cancelReviewBtn');
        if (cancelBtn) {
            cancelBtn.addEventListener('click', () => this.handleCancelReview());
        }

        // Textarea events for Facebook-style interaction
        const textarea = document.getElementById('reviewComment');
        if (textarea) {
            textarea.addEventListener('input', () => this.handleTextareaInput());
            textarea.addEventListener('focus', () => this.handleTextareaFocus());
            textarea.addEventListener('blur', () => this.handleTextareaBlur());
        }

        // Close menus when clicking outside
        document.addEventListener('click', (e) => {
            if (!e.target.closest('.review-actions')) {
                document.querySelectorAll('.review-menu').forEach(menu => {
                    menu.style.display = 'none';
                });
            }
        });
    }

    bindStarRatingEvents() {
        // Star rating for new review - updated for wrapper structure
        const starWrappers = document.querySelectorAll('.star-wrapper');
        console.log('Found star wrappers:', starWrappers.length);
        
        // Remove all existing event listeners by cloning nodes
        starWrappers.forEach((wrapper, index) => {
            const newWrapper = wrapper.cloneNode(true);
            wrapper.parentNode.replaceChild(newWrapper, wrapper);
        });
        
        // Re-select after cloning
        const newStarWrappers = document.querySelectorAll('.star-wrapper');
        console.log('Found new star wrappers:', newStarWrappers.length);
        
        newStarWrappers.forEach((wrapper, index) => {
            console.log(`Binding events for wrapper ${index + 1}`);
            
            wrapper.addEventListener('click', (e) => {
                e.preventDefault();
                e.stopPropagation();
                console.log('Star clicked!', e.currentTarget);
                this.handleStarClick(e);
            });
            
            wrapper.addEventListener('mouseenter', (e) => {
                e.preventDefault();
                e.stopPropagation();
                this.handleStarHover(e);
            });
        });

        // Star container mouse leave
        const starsContainer = document.querySelector('.stars');
        if (starsContainer) {
            starsContainer.addEventListener('mouseleave', () => this.handleStarsLeave());
        }
    }

    handleStarClickDirect(rating) {
        console.log('Star clicked directly:', rating);
        this.currentRating = rating;
        document.getElementById('ratingValue').value = rating;
        
        this.updateStarDisplay(rating);
        this.updateRatingText(rating);
    }

    handleStarHoverDirect(rating) {
        this.updateStarDisplay(rating, true);
    }

    handleStarClick(e) {
        console.log('Star clicked!', e.currentTarget);
        const wrapper = e.currentTarget;
        const rating = parseInt(wrapper.dataset.rating);
        console.log('Rating:', rating);
        
        this.currentRating = rating;
        document.getElementById('ratingValue').value = rating;
        
        this.updateStarDisplay(rating);
        this.updateRatingText(rating);
    }

    handleStarHover(e) {
        const wrapper = e.currentTarget;
        const rating = parseInt(wrapper.dataset.rating);
        this.updateStarDisplay(rating, true);
    }

    handleStarsLeave() {
        this.updateStarDisplay(this.currentRating);
    }

    handleFilterClick(e) {
        const filterBtn = e.currentTarget;
        const filter = filterBtn.dataset.filter;
        
        // Update active button
        document.querySelectorAll('.filter-btn').forEach(btn => {
            btn.classList.remove('active');
            btn.style.background = 'white';
            btn.style.color = '#333';
            btn.style.borderColor = '#ddd';
        });
        
        filterBtn.classList.add('active');
        filterBtn.style.background = '#e74c3c';
        filterBtn.style.color = 'white';
        filterBtn.style.borderColor = '#e74c3c';
        
        // Load reviews with filter
        this.currentFilter = filter;
        this.loadReviews(1, filter);
    }

    handleEditStarClick(e) {
        const rating = parseInt(e.target.dataset.rating);
        this.editRating = rating;
        document.getElementById('editRatingValue').value = rating;
        
        this.updateStarDisplay('.edit-star-rating', rating);
    }

    updateStarDisplay(rating, isHover = false) {
        console.log('Updating star display:', rating, isHover);
        const wrappers = document.querySelectorAll('.star-wrapper');
        console.log('Found wrappers:', wrappers.length);
        
        wrappers.forEach((wrapper, index) => {
            const star = wrapper.querySelector('.star-rating');
            const starRating = index + 1;
            
            if (starRating <= rating) {
                star.className = 'fas fa-star star-rating active';
                star.style.color = '#ffc107';
                wrapper.classList.add('active');
            } else {
                star.className = 'far fa-star star-rating';
                star.style.color = '#ddd';
                wrapper.classList.remove('active');
            }
        });
    }

    updateRatingText(rating) {
        const ratingTexts = ['', 'Rất tệ', 'Tệ', 'Bình thường', 'Tốt', 'Rất tốt'];
        const ratingTextElement = document.getElementById('ratingText');
        const ratingNumberElement = document.getElementById('ratingNumber');
        
        if (ratingTextElement) {
            ratingTextElement.textContent = ratingTexts[rating];
        }
        
        if (ratingNumberElement) {
            ratingNumberElement.textContent = rating;
        }
        
        // Update submit button state
        this.updateSubmitButtonState();
    }

    handleTextareaInput() {
        this.updateSubmitButtonState();
    }

    handleTextareaFocus() {
        const textarea = document.getElementById('reviewComment');
        const cancelBtn = document.getElementById('cancelReviewBtn');
        
        if (textarea && cancelBtn) {
            textarea.style.borderColor = '#007bff';
            cancelBtn.style.display = 'inline-block';
        }
    }

    handleTextareaBlur() {
        const textarea = document.getElementById('reviewComment');
        const cancelBtn = document.getElementById('cancelReviewBtn');
        
        if (textarea && cancelBtn) {
            textarea.style.borderColor = '#ddd';
            // Hide cancel button if no content
            if (!textarea.value.trim() && this.currentRating === 0) {
                cancelBtn.style.display = 'none';
            }
        }
    }

    handleCancelReview() {
        this.resetForm();
        const cancelBtn = document.getElementById('cancelReviewBtn');
        if (cancelBtn) {
            cancelBtn.style.display = 'none';
        }
    }

    updateSubmitButtonState() {
        const submitBtn = document.getElementById('submitReviewBtn');
        const textarea = document.getElementById('reviewComment');
        
        if (submitBtn && textarea) {
            const hasRating = this.currentRating > 0;
            const hasComment = textarea.value.trim().length > 0;
            
            if (hasRating || hasComment) {
                submitBtn.disabled = false;
                submitBtn.style.opacity = '1';
                submitBtn.style.cursor = 'pointer';
            } else {
                submitBtn.disabled = true;
                submitBtn.style.opacity = '0.5';
                submitBtn.style.cursor = 'not-allowed';
            }
        }
    }

    async handleSubmitReview(e) {
        e.preventDefault();
        
        // Get rating from hidden input or global variable
        const ratingValue = document.getElementById('ratingValue').value;
        const rating = parseInt(ratingValue) || 0;
        
        console.log('Submitting review with rating:', rating);
        
        if (rating === 0) {
            this.showAlert('Vui lòng chọn số sao đánh giá!', 'warning');
            return;
        }
        
        const formData = new FormData();
        formData.append('product_id', this.productId);
        formData.append('rating', rating);
        formData.append('comment', document.getElementById('reviewComment').value);
        
        try {
            const response = await fetch('/api/add-review/', {
                method: 'POST',
                headers: {
                    'X-CSRFToken': this.getCookie('csrftoken')
                },
                body: formData
            });
            
            const data = await response.json();
            
            if (data.success) {
                this.showAlert('Đánh giá thành công!', 'success');
                this.resetForm();
                this.loadReviews(1);
            } else {
                this.showAlert(data.error || 'Có lỗi xảy ra khi gửi đánh giá', 'error');
            }
        } catch (error) {
            console.error('Error:', error);
            this.showAlert('Có lỗi xảy ra khi gửi đánh giá', 'error');
        }
    }

    resetForm() {
        document.getElementById('reviewForm').reset();
        
        // Reset global rating variable
        if (typeof selectedRating !== 'undefined') {
            selectedRating = 0;
        }
        
        // Reset stars display
        const stars = document.querySelectorAll('.stars span');
        stars.forEach(star => {
            star.style.color = '#ddd';
        });
        
        // Reset rating display
        const ratingNumberElement = document.getElementById('ratingNumber');
        const ratingTextElement = document.getElementById('ratingText');
        if (ratingNumberElement) {
            ratingNumberElement.textContent = '0';
        }
        if (ratingTextElement) {
            ratingTextElement.textContent = 'Chọn số sao';
        }
        
        // Reset hidden input
        document.getElementById('ratingValue').value = '';
        
        // Reset textarea
        const textarea = document.getElementById('reviewComment');
        const cancelBtn = document.getElementById('cancelReviewBtn');
        if (textarea) {
            textarea.style.borderColor = '#ddd';
        }
        if (cancelBtn) {
            cancelBtn.style.display = 'none';
        }
        
        // Reset submit button
        const submitBtn = document.getElementById('submitReviewBtn');
        if (submitBtn) {
            submitBtn.disabled = true;
            submitBtn.style.opacity = '0.5';
            submitBtn.style.cursor = 'not-allowed';
        }
    }

    async loadReviews(page, filter = 'all') {
        try {
            let url = `/api/product/${this.productId}/reviews/?page=${page}&per_page=5`;
            if (filter && filter !== 'all') {
                url += `&filter=${filter}`;
            }
            
            const response = await fetch(url);
            const data = await response.json();
            
            if (data.success) {
                this.displayReviews(data.reviews);
                this.displayPagination(data.pagination);
                this.updateRatingStats(data.rating_stats);
                this.currentPage = page;
            } else {
                this.showNoReviews();
            }
        } catch (error) {
            console.error('Error:', error);
            this.showError('Có lỗi xảy ra khi tải đánh giá');
        }
    }

    displayReviews(reviews) {
        const container = document.getElementById('reviewsContainer');
        
        console.log('Displaying reviews:', reviews);
        
        if (reviews.length === 0) {
            this.showNoReviews();
            return;
        }
        
        let html = '';
        reviews.forEach(review => {
            console.log('Processing review:', review);
            const isCurrentUser = this.userId === review.user_id;
            const userInitial = review.user_name.charAt(0).toUpperCase();
            
            html += `
                <div class="review-item facebook-style" style="background: #fff; border-radius: 8px; padding: 16px; margin-bottom: 16px; box-shadow: 0 1px 3px rgba(0,0,0,0.1);">
                    <!-- Review Header -->
                    <div class="review-header" style="display: flex; align-items: flex-start; margin-bottom: 12px;">
                        <div class="user-avatar" style="width: 40px; height: 40px; background: #ff6b9d; border-radius: 50%; display: flex; align-items: center; justify-content: center; color: white; font-weight: bold; margin-right: 12px; flex-shrink: 0;">
                            ${userInitial}
                        </div>
                        <div class="user-info" style="flex: 1;">
                            <div class="user-name" style="font-weight: 600; color: #333; font-size: 15px; margin-bottom: 4px;">
                                ${this.escapeHtml(review.user_name)}
                            </div>
                            <div class="review-meta" style="color: #666; font-size: 13px; margin-bottom: 8px;">
                                <span class="review-date">${this.formatDate(review.created_at)}</span>
                                ${review.updated_at !== review.created_at ? `
                                    <span style="color: #999; margin-left: 8px;">
                                        (đã chỉnh sửa)
                                    </span>
                                ` : ''}
                            </div>
                            
                            <!-- Product Metadata (only show if available) -->
                            ${review.variant_info || review.material || review.matches_description || review.color_info ? `
                                <div class="product-metadata" style="background: #f8f9fa; padding: 8px 12px; border-radius: 4px; font-size: 12px; color: #666; margin-bottom: 8px;">
                                    ${review.variant_info ? `<div style="margin-bottom: 2px;"><strong>Phân loại hàng:</strong> ${review.variant_info}</div>` : ''}
                                    ${review.material ? `<div style="margin-bottom: 2px;"><strong>Chất liệu:</strong> ${review.material}</div>` : ''}
                                    ${review.matches_description ? `<div style="margin-bottom: 2px;"><strong>Đúng với mô tả:</strong> ${review.matches_description}</div>` : ''}
                                    ${review.color_info ? `<div><strong>Màu sắc:</strong> ${review.color_info}</div>` : ''}
                                </div>
                            ` : ''}
                        </div>
                        ${isCurrentUser ? `
                            <div class="review-actions" style="position: relative; margin-left: 8px;">
                                <button class="action-btn" onclick="reviewManager.toggleReviewMenu(${review.id})" style="background: none; border: none; color: #666; cursor: pointer; padding: 4px; border-radius: 50%; width: 32px; height: 32px; display: flex; align-items: center; justify-content: center;">
                                    <i class="fas fa-ellipsis-h"></i>
                                </button>
                                <div id="reviewMenu${review.id}" class="review-menu" style="position: absolute; top: 100%; right: 0; background: white; border: 1px solid #ddd; border-radius: 6px; box-shadow: 0 2px 8px rgba(0,0,0,0.15); z-index: 1000; display: none; min-width: 120px;">
                                    <button onclick="reviewManager.editReview(${review.id}, ${review.rating}, '${this.escapeHtml(review.comment).replace(/'/g, "\\'")}')" style="width: 100%; padding: 8px 12px; border: none; background: none; text-align: left; cursor: pointer; font-size: 14px; color: #333;">
                                        <i class="fas fa-edit" style="margin-right: 8px;"></i>Sửa
                                    </button>
                                    <button onclick="reviewManager.deleteReview(${review.id})" style="width: 100%; padding: 8px 12px; border: none; background: none; text-align: left; cursor: pointer; font-size: 14px; color: #dc3545;">
                                        <i class="fas fa-trash" style="margin-right: 8px;"></i>Xóa
                                    </button>
                                </div>
                            </div>
                        ` : ''}
                    </div>
                    
                    <!-- Review Content with Rating -->
                    <div class="review-content" style="margin-bottom: 12px;">
                        <!-- Comment with rating inside -->
                        <div class="comment-box" style="background: #f8f9fa; padding: 12px; border-radius: 8px; border-left: 3px solid #ffc107;">
                            <div class="comment-header" style="display: flex; align-items: center; gap: 8px; margin-bottom: 8px;">
                                <div class="rating-stars" style="display: flex; gap: 2px;">
                                    ${this.generateStarHTML(review.rating)}
                                </div>
                                <span style="font-size: 16px; font-weight: bold; color: #ffc107;">${review.rating}</span>
                                <span style="color: #666; font-size: 14px;">/ 5</span>
                                <span style="color: #666; font-size: 14px; font-weight: 500;">${this.getRatingText(review.rating)}</span>
                            </div>
                            <div class="comment-text" style="color: #333; font-size: 15px; line-height: 1.5;">
                                ${review.comment ? this.escapeHtml(review.comment) : '<em style="color: #999;">Không có bình luận</em>'}
                            </div>
                        </div>
                    </div>
                    
                    <!-- Media Attachments (only show if available) -->
                    ${review.media_attachments && review.media_attachments.length > 0 ? `
                        <div class="media-attachments" style="display: flex; gap: 8px; margin-bottom: 12px;">
                            ${review.media_attachments.map(media => `
                                <div class="media-item" style="width: 80px; height: 80px; border-radius: 4px; overflow: hidden; position: relative; cursor: pointer;">
                                    ${media.type === 'video' ? `
                                        <video style="width: 100%; height: 100%; object-fit: cover;">
                                            <source src="${media.url}" type="video/mp4">
                                        </video>
                                        <div style="position: absolute; top: 4px; right: 4px; background: rgba(0,0,0,0.7); color: white; padding: 2px 4px; border-radius: 2px; font-size: 10px;">
                                            ${media.duration || '0:06'}
                                        </div>
                                    ` : `
                                        <img src="${media.url}" alt="Review image" style="width: 100%; height: 100%; object-fit: cover;">
                                    `}
                                </div>
                            `).join('')}
                        </div>
                    ` : ''}
                    
                    <!-- Seller Response -->
                    ${review.seller_response ? `
                        <div class="seller-response" style="background: #f8f9fa; padding: 12px; border-radius: 4px; margin-bottom: 12px; border-left: 3px solid #007bff;">
                            <div style="font-weight: 600; color: #333; font-size: 14px; margin-bottom: 4px;">
                                Phản Hồi Của Người Bán
                            </div>
                            <div style="color: #666; font-size: 14px;">
                                ${this.escapeHtml(review.seller_response)}
                            </div>
                        </div>
                    ` : ''}
                    
                    <!-- Review Actions -->
                    <div class="review-footer" style="display: flex; align-items: center; justify-content: space-between; padding-top: 8px; border-top: 1px solid #f0f0f0;">
                        <div style="display: flex; align-items: center;">
                            <button class="like-btn" onclick="reviewManager.likeReview(${review.id})" style="background: none; border: none; color: #666; cursor: pointer; padding: 4px 8px; border-radius: 4px; font-size: 13px; display: flex; align-items: center;">
                                <i class="far fa-thumbs-up" style="margin-right: 4px;"></i>
                                <span>${review.likes_count || 0}</span>
                            </button>
                        </div>
                        <div class="review-menu-dots" style="color: #666; cursor: pointer;">
                            <i class="fas fa-ellipsis-v"></i>
                        </div>
                    </div>
                </div>
            `;
        });
        
        container.innerHTML = html;
    }

    generateStarHTML(rating) {
        let html = '';
        for (let i = 1; i <= 5; i++) {
            if (i <= rating) {
                html += '<span style="color: #ffc107; font-size: 16px;">★</span>';
            } else {
                html += '<span style="color: #ddd; font-size: 16px;">★</span>';
            }
        }
        return html;
    }

    getRatingText(rating) {
        const ratingTexts = ['', 'Rất tệ', 'Tệ', 'Bình thường', 'Tốt', 'Rất tốt'];
        return ratingTexts[rating] || '';
    }

    formatDate(dateString) {
        try {
            // Handle different date formats from backend
            let date;
            
            // If it's already in DD/MM/YYYY HH:MM format, parse it manually
            if (dateString.includes('/') && dateString.includes(':')) {
                const [datePart, timePart] = dateString.split(' ');
                const [day, month, year] = datePart.split('/');
                const [hour, minute] = timePart.split(':');
                date = new Date(year, month - 1, day, hour, minute);
            } else {
                // Try standard Date parsing
                date = new Date(dateString);
            }
            
            // Check if date is valid
            if (isNaN(date.getTime())) {
                console.error('Invalid date:', dateString);
                return 'Ngày không hợp lệ';
            }
            
            const now = new Date();
            const diffTime = Math.abs(now - date);
            const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
            
            if (diffDays === 0) {
                return 'Hôm nay';
            } else if (diffDays === 1) {
                return 'Hôm qua';
            } else if (diffDays < 7) {
                return `${diffDays} ngày trước`;
            } else {
                return date.toLocaleDateString('vi-VN', {
                    year: 'numeric',
                    month: '2-digit',
                    day: '2-digit'
                });
            }
        } catch (error) {
            console.error('Error formatting date:', error, 'Input:', dateString);
            return 'Ngày không hợp lệ';
        }
    }

    toggleReviewMenu(reviewId) {
        // Close all other menus
        document.querySelectorAll('.review-menu').forEach(menu => {
            if (menu.id !== `reviewMenu${reviewId}`) {
                menu.style.display = 'none';
            }
        });
        
        // Toggle current menu
        const menu = document.getElementById(`reviewMenu${reviewId}`);
        if (menu) {
            menu.style.display = menu.style.display === 'none' ? 'block' : 'none';
        }
    }

    likeReview(reviewId) {
        // Placeholder for like functionality
        console.log('Like review:', reviewId);
    }

    showReplyForm(reviewId) {
        // Placeholder for reply functionality
        console.log('Show reply form for review:', reviewId);
    }

    displayPagination(pagination) {
        const container = document.getElementById('paginationContainer');
        
        if (pagination.total_pages <= 1) {
            container.innerHTML = '';
            return;
        }
        
        let html = '<nav><ul class="pagination justify-content-center">';
        
        // Previous button
        if (pagination.has_prev) {
            html += `<li class="page-item"><a class="page-link" href="#" onclick="reviewManager.loadReviews(${pagination.current_page - 1})">Trước</a></li>`;
        }
        
        // Page numbers
        for (let i = 1; i <= pagination.total_pages; i++) {
            if (i === pagination.current_page) {
                html += `<li class="page-item active"><span class="page-link">${i}</span></li>`;
            } else {
                html += `<li class="page-item"><a class="page-link" href="#" onclick="reviewManager.loadReviews(${i})">${i}</a></li>`;
            }
        }
        
        // Next button
        if (pagination.has_next) {
            html += `<li class="page-item"><a class="page-link" href="#" onclick="reviewManager.loadReviews(${pagination.current_page + 1})">Sau</a></li>`;
        }
        
        html += '</ul></nav>';
        container.innerHTML = html;
    }

    updateRatingStats(stats) {
        const avgRatingElement = document.getElementById('avgRating');
        const totalReviewsElement = document.getElementById('totalReviews');
        
        if (avgRatingElement) avgRatingElement.textContent = stats.avg_rating || '0.0';
        if (totalReviewsElement) totalReviewsElement.textContent = stats.total_reviews || '0';
        
        // Update overall stars
        this.updateOverallStars(stats.avg_rating || 0);
        
        // Filter counts are now handled by Django template, no need to update here
    }

    updateOverallStars(avgRating) {
        const overallStars = document.getElementById('overallStars');
        if (!overallStars) return;
        
        let starsHtml = '';
        for (let i = 1; i <= 5; i++) {
            if (i <= Math.round(avgRating)) {
                starsHtml += '<i class="fas fa-star" style="color: #ffc107; margin-right: 2px;"></i>';
            } else {
                starsHtml += '<i class="far fa-star" style="color: #ddd; margin-right: 2px;"></i>';
            }
        }
        overallStars.innerHTML = starsHtml;
    }

    updateRatingBars(stats) {
        const total = stats.total_reviews;
        if (total === 0) return;
        
        const ratings = ['5', '4', '3', '2', '1'];
        ratings.forEach(rating => {
            const barElement = document.getElementById(`rating${rating}Bar`);
            const countElement = document.getElementById(`rating${rating}Count`);
            
            if (barElement && countElement) {
                const percentage = (stats.rating_distribution[rating] / total * 100);
                barElement.style.width = percentage + '%';
                countElement.textContent = stats.rating_distribution[rating];
            }
        });
    }

    editReview(reviewId, rating, comment) {
        this.editRating = rating;
        document.getElementById('editReviewId').value = reviewId;
        document.getElementById('editRatingValue').value = rating;
        document.getElementById('editReviewComment').value = comment;
        
        this.updateStarDisplay('.edit-star-rating', rating);
        
        // Show modal (assuming Bootstrap is available)
        if (typeof $ !== 'undefined') {
            $('#editReviewModal').modal('show');
        }
    }

    async handleSaveEdit() {
        const formData = new FormData();
        formData.append('review_id', document.getElementById('editReviewId').value);
        formData.append('rating', document.getElementById('editRatingValue').value);
        formData.append('comment', document.getElementById('editReviewComment').value);
        
        try {
            const response = await fetch('/api/update-review/', {
                method: 'POST',
                headers: {
                    'X-CSRFToken': this.getCookie('csrftoken')
                },
                body: formData
            });
            
            const data = await response.json();
            
            if (data.success) {
                this.showAlert('Cập nhật đánh giá thành công!', 'success');
                if (typeof $ !== 'undefined') {
                    $('#editReviewModal').modal('hide');
                }
                this.loadReviews(this.currentPage);
            } else {
                this.showAlert(data.error || 'Có lỗi xảy ra khi cập nhật đánh giá', 'error');
            }
        } catch (error) {
            console.error('Error:', error);
            this.showAlert('Có lỗi xảy ra khi cập nhật đánh giá', 'error');
        }
    }

    async deleteReview(reviewId) {
        if (!confirm('Bạn có chắc chắn muốn xóa đánh giá này không?')) {
            return;
        }
        
        const formData = new FormData();
        formData.append('review_id', reviewId);
        
        try {
            const response = await fetch('/api/delete-review/', {
                method: 'POST',
                headers: {
                    'X-CSRFToken': this.getCookie('csrftoken')
                },
                body: formData
            });
            
            const data = await response.json();
            
            if (data.success) {
                this.showAlert('Xóa đánh giá thành công!', 'success');
                this.loadReviews(this.currentPage);
            } else {
                this.showAlert(data.error || 'Có lỗi xảy ra khi xóa đánh giá', 'error');
            }
        } catch (error) {
            console.error('Error:', error);
            this.showAlert('Có lỗi xảy ra khi xóa đánh giá', 'error');
        }
    }

    showNoReviews() {
        const container = document.getElementById('reviewsContainer');
        if (container) {
            container.innerHTML = '<div class="text-center" style="padding: 40px; color: #666;">Chưa có đánh giá nào</div>';
        }
    }

    showError(message) {
        const container = document.getElementById('reviewsContainer');
        if (container) {
            container.innerHTML = `<div class="text-center" style="padding: 40px; color: #dc3545;">${message}</div>`;
        }
    }

    showAlert(message, type = 'info') {
        // Create alert element
        const alertClass = {
            'success': 'alert-success',
            'error': 'alert-danger',
            'warning': 'alert-warning',
            'info': 'alert-info'
        }[type] || 'alert-info';
        
        const alertHtml = `
            <div class="alert ${alertClass} alert-dismissible fade show" role="alert" style="position: fixed; top: 20px; right: 20px; z-index: 9999; min-width: 300px;">
                ${message}
                <button type="button" class="close" data-dismiss="alert">
                    <span>&times;</span>
                </button>
            </div>
        `;
        
        // Remove existing alerts
        document.querySelectorAll('.alert').forEach(alert => alert.remove());
        
        // Add new alert
        document.body.insertAdjacentHTML('beforeend', alertHtml);
        
        // Auto remove after 5 seconds
        setTimeout(() => {
            const alert = document.querySelector('.alert');
            if (alert) {
                alert.remove();
            }
        }, 5000);
    }

    escapeHtml(text) {
        if (!text) return '';
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }
}

// Global functions for backward compatibility
function loadReviews(page) {
    if (window.reviewManager) {
        window.reviewManager.loadReviews(page);
    }
}

function editReview(reviewId, rating, comment) {
    if (window.reviewManager) {
        window.reviewManager.editReview(reviewId, rating, comment);
    }
}

function deleteReview(reviewId) {
    if (window.reviewManager) {
        window.reviewManager.deleteReview(reviewId);
    }
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    // Get product ID and user ID from the page
    const productId = window.PRODUCT_ID || null;
    const userId = window.USER_ID || null;
    
    if (productId) {
        window.reviewManager = new ReviewManager(productId, userId);
    }
});
